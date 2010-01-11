from google.appengine.api import memcache
import datetime
import plugin.rsrbr
import plugin.rbrtm
import models
import time_util
import itertools

PLUGINS = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }
POINTS = range(100, 1, -2)

## todo:
##voor het starten v/d rally: +2 punten
##met als doel zoveel mogelijk deelnemers te krijgen in iedere rally
##
##voor iedereen die finished ZONDER de 'retire' button te gebruiken: +2 punten
##met als doel dat er minder gepushed zal worden op de proeven, en zo ook in de realiteit,
##als je zodanig crashed dat het over is zou je normaal al niet terug kunnen komen in die rally
##
##voor degene met de meeste snelste tijden: +2 punten
##de winnaar van de rally is niet altijd de snelste van de rally, een soort beloning voor de 'man of the match'

class Points(object):
    def __init__(self, nr):
        self.points = 0
        self.relevant = False
        self.nr = nr
        self.present = False

    def __cmp__(self, p):
        c = self.points - p.points
        if c:
            return c
        return self.nr - p.nr

# all championship points for one driver, including total and position in standings
class DriverStandings(object):
    def __init__(self, plugin_id, rally_count):
        self.plugin_id = plugin_id
        self.rally_points = [Points(p) for p in range(rally_count)]
        self.total = 0
        self.pos = 0
        self.pos_s = ""
        self.name = ""
        self.country = ""

    def __cmp__(self, ds):
        c = self.total - ds.total
        if c:
            return c
        # don't use reversed(zip(plist1, plist2)) because iterators are more efficient
        plist1 = reversed(self.rally_points)
        plist2 = reversed(ds.rally_points)
        for p1, p2 in itertools.izip(plist1, plist2):
            c = p1.points - p2.points
            if c:
                return c
        return 0


def clear_cache():
    memcache.flush_all()


def import_rally(rally):
    name = rally.get_import_name()
    if rally.champ.is_public():
        roadbook = PLUGINS[rally.champ.plugin].roadbook_public(name, rally.session_count)
    else:
        roadbook = PLUGINS[rally.champ.plugin].roadbook(name)
    if not roadbook:
        return False
    rally.import_roadbook(roadbook)
    return True

def reimport_rally(rally):
    if not rally.champ.is_public():
        roadbook = PLUGINS[rally.champ.plugin].roadbook2(rally.get_import_name(), rally.leg_count)
        if not roadbook:
            return False
        rally.import_stages(roadbook.stages)
    return True

def parse_plugin_ids(ids):
    return map(lambda pid: pid.strip(',;/|-+_'), ids.split())


class Context(object):
    def __init__(self, champ, rally, stage, cls, flt):
        self.champ = champ
        self.rally = rally
        self.stage = stage
        self.cls = cls
        self.flt = flt

    def __str__(self):
        return 'stage %s, class %s, filter %s' % (self.stage, self.cls, self.flt)
    
    def props(self):
        # class and filter are globally available, even if not used
        p = {}
        p['class'] = self.cls
        p['filter'] = self.flt
        if self.champ:
            p['champ'] = self.champ
            if self.rally:
                p['rally'] = self.rally
                p['stage'] = self.stage
                p['prevstage'] = self.prev_stage()
                p['nextstage'] = self.next_stage()
                if self.stage:
                    p['stage_obj'] = self.get_stage_obj()
        return p

    def is_overall(self):
        return self.stage == 0
    
    def is_filtered(self):
        return self.flt != 0
    
    def prev_stage(self):
        return self.stage - 1 if self.stage > 1 else 0

    def next_stage(self):
        return self.stage + 1 if self.stage < self.rally.stage_count else 0

    def get_stage_obj(self):
        return self.rally.get_stage(self.stage)

    def make_results_key(self):
        prefix = 'results'
        if self.cls:
            return '%s_%s_%s_%s_%s' % (self.flt, prefix, self.rally.name, self.cls, self.stage)
        return '%s_%s_%s_%s' % (self.flt, prefix, self.rally.name, self.stage)

    def make_live_results_key(self):
        return 'liveresults_%s_%s' % (self.rally, self.stage)

    def make_standings_key(self):
        prefix = 'standings'
        if self.cls:
            return '%s_%s_%s_%s' % (self.flt, prefix, self.champ.name, self.cls)
        return '%s_%s_%s' % (self.flt, prefix, self.champ.name)

    def driver_pos_s(self, driver):
        self.champ = driver.champ
        ds = self.driver_standing(driver)
        self.champ = None
        return ds and ds.pos_s or '-'

    def driver_standing(self, driver):
        standings = self.cached_standings()
        for ds in standings:
            if ds.plugin_id == driver.plugin_id:
                return ds
        return None

    def top_three(self):
        return map(lambda ds: {'name': ds.name, 'country': ds.country, 'points': ds.total}, self.cached_standings()[:3])
        
    def xml_standings(self):
        return map(lambda ds: (ds.pos_s, ds.name, ds.country, ds.total), self.cached_standings())

    def cached_standings(self):
        key = self.make_standings_key()
        value = memcache.get(key)
        if value is None:
            value = self.standings()
            # do not cache empty standings
            if value:
                memcache.add(key, value, time_util.SECS_IN_HOUR)
        return value

    def standings(self):
        today = time_util.today()
        rallies = self.champ.rallies()
        count = rallies.count()
        standings = {}
        self.stage = 0

        # calculate driver points for each rally
        for r, rally in enumerate(rallies):
            if rally.are_results_imported():
                self.rally = rally
                results = self.cached_results()
                for i, result in enumerate(results):
                    plugin_id = result.plugin_id
                    ds = standings.get(plugin_id)
                    if ds is None:
                        ds = DriverStandings(plugin_id, count)
                        ds.name = result.name
                        ds.country = result.country
                        standings[plugin_id] = ds
                    rally_points = ds.rally_points[r]
                    rally_points.points = result.points
                    rally_points.present = True     # driver was there
        self.rally = None

        # calculate total points, including the best relevant rally results only
        # total points are appended to the end of the rally points list
        relevant_rally_count = min(count, self.champ.relevant_rally_count) if self.champ.relevant_rally_count > 0 else count
        for ds in standings.values():
            rally_points = sorted(ds.rally_points, reverse = True)
            rally_points = rally_points[:relevant_rally_count]
            total_points = 0
            for points in rally_points:
                total_points += points.points
                points.relevant = True    # mark as relevant
            ds.total = total_points

        # sort on drivers with most total points
        # if total is equal, rally results from last to first will decide order
        sorted_standings = sorted(standings.values(), reverse = True)
        return self._calc_standing_positions(sorted_standings)

    def _calc_standing_positions(self, standings):
        prev_points = -1
        pos = 1
        for i, ds in enumerate(standings):
            points = ds.total
            if points != prev_points:
                pos = i + 1
                pos_s = '%d.' % pos
            else:
                pos_s = '%d=' % pos
            ds.pos = pos
            ds.pos_s = pos_s
            prev_points = points
        return standings


    def csv_results(self):
        self.stage = 0
        results = self.cached_results()
        return map(models.Result.csv_values, results)


    def cached_results(self):
        key = self.make_results_key()
        value = memcache.get(key)
        if value is None:
            value = self.results()
            # do not cache empty results
            if value:
                memcache.add(key, value)
        return value


    def results(self):
        if self.rally.are_results_imported(self.stage):
            raw_results = self.rally.get_results(self.stage)
        else:
            raw_results = PLUGINS[self.champ.plugin].results(self.rally, self.stage)
            if raw_results:
                # do not import before rally is finished
                if self.rally.is_finished():
                    self.rally.import_results(self.stage, raw_results)
                    if not self.stage:
                        # todo: only flush cached standings
                        clear_cache()
        return self._process_results(raw_results)

    def live_results(self):
        if self.rally.are_live_results_available():
            raw_results = PLUGINS[self.champ.plugin].live_results(self.rally, self.stage)
            # cache last known live result
            key = self.make_live_results_key()
            if raw_results:
                memcache.add(key, raw_results, time_util.SECS_IN_DAY)
            else:
                raw_results = memcache.get(key)
                if raw_results is None:
                    raw_results = ()
            return self._process_results(raw_results)
        return ()

    def _process_results(self, results):
        # filter on car class
        if self.cls:
            results = filter(lambda result: self.cls == result.car_class, results)
        # filter on participant filter
        results = self.champ.filter_results(results, self.flt)
        return results and self._calc_result_points(list(results))

    def _calc_result_points(self, results):
        # append diff to first, diff to prev, position and points to each result
        # position will be equal as long as diff to prev is zero
        first = results[0]
        first_t = first.t3
        prev_t = first_t
        pos = 1
        points = POINTS[0]
        points_len = len(POINTS)
        for i, result in enumerate(results):
            t = result.t3
            diff_prev_t = t - prev_t
            if diff_prev_t or i == 0:
                points = POINTS[i] if i < points_len else 0
                pos = i + 1
                pos_s = '%d.' % pos
            else:
                pos_s = '%d=' % pos
            result.set_extra(t - first_t, diff_prev_t, pos_s, points)
            prev_t = t
        return results
