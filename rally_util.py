from google.appengine.api import memcache
import datetime
import plugin.rsrbr
import plugin.rbrtm
import models
import time_util

PLUGINS = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }
POINTS = range(100, 1, -2)


class Points:
    def __init__(self, nr):
        self.points = 0
        self.relevant = False
        self.nr = nr

    def __cmp__(self, p):
        c = self.points - p.points
        if c:
            return c
        return self.nr - p.nr

# all championship points for one driver, including total and position in standings
class DriverStandings:
    def __init__(self, plugin_id, rally_count):
        self.plugin_id = plugin_id
        self.rally_points = [Points(p) for p in range(0, rally_count)]
        self.total = 0
        self.pos = 0
        self.pos_s = ""
        self.name = ""
        self.country = ""

    def __cmp__(self, ds):
        c = self.total - ds.total
        if c:
            return c
        plist1 = self.rally_points
        plist2 = ds.rally_points
        for i in range(len(plist1) - 1, -1, -1):
            c = plist1[i].points - plist2[i].points
            if c:
                return c
        return 0


def _make_results_key(prefix, rally, cls, stage, raw):
    r = '_' if raw else ''
    if cls:
        return '%s%s_%s_%s_%s' % (r, prefix, rally.name, cls, stage)
    return '%s%s_%s_%s' % (r, prefix, rally.name, stage)

def make_results_key(rally, cls, stage, raw):
    return _make_results_key('results', rally, cls, stage, raw)

def make_live_results_key(rally, stage):
    return 'liveresults_%s_%s' % (rally, stage)

def _make_standings_key(prefix, champ, cls, raw):
    r = '_' if raw else ''
    if cls:
        return '%s%s_%s_%s' % (r, prefix, champ.name, cls)
    return '%s%s_%s' % (r, prefix, champ.name)

def make_standings_key(champ, cls, raw):
    return _make_standings_key('standings', champ, cls, raw)

def clear_cache():
    memcache.flush_all()


def import_rally(rally):
    roadbook = PLUGINS[rally.champ.plugin].roadbook(rally.get_import_name())
    if not roadbook:
        return False
    rally_info, stages = roadbook
    start_date, end_date, img_link = rally_info
    if start_date:
        rally.start_date = start_date
    elif not rally.start_date:
        rally.start_date = time_util.today()
    if end_date:
        rally.end_date = end_date
    elif not rally.end_date:
        rally.end_date = rally.start_date
    if img_link:
        rally.image_link = img_link
    rally.stage_count = len(stages)
    rally.put()
    rally.import_stages(stages)
    return True

def reimport_rally(rally):
    roadbook = PLUGINS[rally.champ.plugin].roadbook2(rally.get_import_name(), rally.leg_count)
    if not roadbook:
        return False
    rally_info, stages = roadbook
    rally.import_stages(stages)
    return True


def driver_pos_s(driver):
    ds = driver_standing(driver)
    return ds and ds.pos_s or '-'

def driver_standing(driver):
    standings = cached_standings(driver.champ, None, False)
    for ds in standings:
        if ds.plugin_id == driver.plugin_id:
            return ds
    return None


def xml_standings(champ, cls, raw = False):
    return map(lambda ds: (ds.pos_s, ds.name, ds.country, ds.total), cached_standings(champ, cls, raw))

def cached_standings(champ, cls, raw):
    key = make_standings_key(champ, cls, raw)
    value = memcache.get(key)
    if value is None:
        value = standings(champ, cls, raw)
        # do not cache empty standings
        if value:
            memcache.add(key, value, 3600)
    return value

def standings(champ, cls, raw):
    today = time_util.today()
    rallies = champ.rally_set.order('start_date')
    count = rallies.count()
    standings = {}

    # calculate driver points for each rally
    for r, rally in enumerate(rallies):
        results = cached_results(champ, rally, cls, 0, raw)
        for i, result in enumerate(results):
            plugin_id = result.plugin_id
            ds = standings.get(plugin_id)
            if ds is None:
                ds = DriverStandings(plugin_id, count)
                ds.name = result.name
                ds.country = result.country
                standings[plugin_id] = ds
            ds.rally_points[r].points = result.points  # points

    # calculate total points, including the best relevant rally results only
    # total points are appended to the end of the rally points list
    relevant_rally_count = min(count, champ.relevant_rally_count) if champ.relevant_rally_count > 0 else count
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
    return _calc_standing_positions(sorted_standings)

def _calc_standing_positions(standings):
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


def csv_results(champ, rally, cls, raw = False):
    def full_result(result):
        return (result.name, result.plugin_id, result.country, result.car_class, result.car, result.time, result.diff1, result.diff2)

    results = cached_results(champ, rally, cls, 0, raw)
    return map(full_result, results)


def cached_results(champ, rally, cls, stage, raw):
    key = make_results_key(rally, cls, stage, raw)
    value = memcache.get(key)
    if value is None:
        value = results(champ, rally, cls, stage, raw)
        # do not cache empty results
        if value:
            memcache.add(key, value)
    return value


def results(champ, rally, cls, stage, raw):
    if rally.are_results_imported(stage):
        raw_results = rally.get_results(stage)
    else:
        raw_results = PLUGINS[champ.plugin].results(rally.get_import_name(), stage)
        if raw_results:
            rally.import_results(stage, raw_results)
            if not stage:
                # todo: only flush cached standings
                clear_cache()
    return _process_results(champ, cls, raw_results, raw)

def live_results(champ, rally, cls, stage, raw):
    if rally.are_live_results_available():
        raw_results = PLUGINS[champ.plugin].live_results(rally, stage)
        # cache last known live result
        key = make_live_results_key(rally, stage)
        if raw_results:
            memcache.add(key, raw_results, 86400)
        else:
            raw_results = memcache.get(key)
            if raw_results is None:
                raw_results = ()
        return _process_results(champ, cls, raw_results, raw)
    return ()

def _process_results(champ, cls, results, raw):
    # filter on car class
    results = filter(lambda result: not cls or cls == result.car_class, results)
    if not raw:
        results = champ.filter_results(results)
    return results and _calc_result_points(list(results))

def _calc_result_points(results):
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
