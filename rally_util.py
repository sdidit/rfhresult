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
        self.plist = [Points(p) for p in range(0, rally_count)]
        self.total = 0
        self.pos = 0
        self.pos_s = ""
        self.name = ""
        self.country = ""

    def __cmp__(self, ds):
        c = self.total - ds.total
        if c:
            return c
        plist1 = self.plist
        plist2 = ds.plist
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

def make_displayable_results_key(rally, cls, stage, raw):
    return _make_results_key('displayable_results', rally, cls, stage, raw)

def _make_standings_key(prefix, champ, cls, raw):
    r = '_' if raw else ''
    if cls:
        return '%s%s_%s_%s' % (r, prefix, champ.name, cls)
    return '%s%s_%s' % (r, prefix, champ.name)

def make_standings_key(champ, cls, raw):
    return _make_standings_key('standings', champ, cls, raw)

def make_displayable_standings_key(champ, cls, raw):
    return _make_standings_key('displayable_standings', champ, cls, raw)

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


def cached_displayable_standings(champ, cls, raw = False):
    key = make_displayable_standings_key(champ, cls, raw)
    value = memcache.get(key)
    if value is None:
        value = displayable_standings(champ, cls, raw)
        # do not cache empty standings
        if value:
            memcache.add(key, value, 3600)
    return value

def displayable_standings(champ, cls, raw):
    def full_standing(ds):
        name = ds.name
        country = ds.country
        if not country in models.ALL_COUNTRIES:
            country = '-'
        if not raw:
            driver = champ.get_driver(ds.plugin_id)
            if driver is not None:
                name = driver.member.name
                country = driver.member.country
        return {'position': ds.pos_s, 'name': name, 'country': country, 'plugin_id': ds.plugin_id,
                'rally_points': ds.plist, 'points': ds.total}

    return map(full_standing, cached_standings(champ, cls, raw))

def xml_standings(champ, cls, raw = False):
    def full_standing(ds):
        name = ds.name
        country = ds.country
        if not country in models.ALL_COUNTRIES:
            country = '-'
        if not raw:
            driver = champ.get_driver(ds.plugin_id)
            if driver is not None:
                name = driver.member.name
                country = driver.member.country
        pos = ds.pos_s
        points = ds.total
        return (pos, name, country, points)

    return map(full_standing, cached_standings(champ, cls, raw))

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
    names = {}

    # calculate driver points for each rally
    for r, rally in enumerate(rallies):
        results = cached_results(champ, rally, cls, 0, raw)
        for i, result in enumerate(results):
            plugin_id = result[0]
            ds = standings.get(plugin_id) or DriverStandings(plugin_id, count)
            ds.plist[r].points = result[-1]  # points
            standings[plugin_id] = ds
            if not plugin_id in names:
                name = result[1]
                country = result[2]
                names[plugin_id] = (name, country)

    # calculate total points, including the best relevant rally results only
    # total points are appended to the end of the rally points list
    relevant_rally_count = min(count, champ.relevant_rally_count) if champ.relevant_rally_count > 0 else count
    for ds in standings.values():
        rally_points = sorted(ds.plist, reverse = True)
        rally_points = rally_points[:relevant_rally_count]
        total_points = 0
        for points in rally_points:
            total_points += points.points
            points.relevant = True    # mark as relevant
        ds.total = total_points

    # sort on drivers with most total points
    # if total is equal, rally results from last to first will decide order
    sorted_standings = sorted(standings.values(), reverse = True)
    return _expand_standings(sorted_standings, names)

def _expand_standings(standings, names):
    # append pos, name and country to each entry
    prev_points = -1
    pos = 1
    for i, ds in enumerate(standings):
        name, country = names[ds.plugin_id]
        points = ds.total
        if points != prev_points:
            pos = i + 1
            pos_s = '%d.' % pos
        else:
            pos_s = '%d=' % pos
        ds.pos = pos
        ds.pos_s = pos_s
        ds.name = name
        ds.country = country
        prev_points = points
    return standings

def cached_displayable_results(champ, rally, cls, stage, raw = False):
    key = make_displayable_results_key(rally, cls, stage, raw)
    value = memcache.get(key)
    if value is None:
        value = displayable_results(champ, rally, cls, stage, raw)
        # do not cache empty results
        if value:
            memcache.add(key, value, 3600)
    return value

def displayable_results(champ, rally, cls, stage, raw):
    results = cached_results(champ, rally, cls, stage, raw)
    return make_displayable_results(results, champ, raw)

def displayable_live_results(champ, rally, cls, stage, raw):
    results = live_results(champ, rally, cls, stage, raw)
    return make_displayable_results(results, champ, raw)

def make_displayable_results(results, champ, raw):
    drivers = champ.plugin_id_driver_map()
    def full_result(result):
        plugin_id, name, country, car_class, car, t1, t2, t3, d1, d2, pos, points = result
        if not country in models.ALL_COUNTRIES:
            country = '-'
        if not raw:
            driver = drivers.get(plugin_id)
            if driver is not None:
                name = driver.member.name
                country = driver.member.country
        split1 = time_util.format_time(t1)
        split2 = time_util.format_time(t2)
        time = time_util.format_time(t3)
        diff1 = time_util.format_time(d1)
        diff2 = time_util.format_time(d2)
        return {'position': pos, 'country': country, 'member': name, 'plugin_id': plugin_id, 'car_class': car_class,
                'car': car, 'split1': split1, 'split2': split2, 'time': time, 'diff_first': diff1, 'diff_prev': diff2,
                'points': points}

    # convert to full result
    #return filter(lambda d: d is not None, map(full_result, results))
    return map(full_result, results)

def csv_results(champ, rally, cls, raw = False):
    drivers = champ.plugin_id_driver_map()
    def full_result(result):
        plugin_id, name, country, car_class, car, t1, t2, t3, d1, d2, pos, points = result
        if not country in models.ALL_COUNTRIES:
            country = '-'
        if not raw:
            driver = drivers.get(plugin_id)
            if driver is not None:
                name = driver.member.name
                country = driver.member.country
        #split1 = time_util.format_time(t1)
        #split2 = time_util.format_time(t2)
        time = time_util.format_time(t3)
        diff1 = time_util.format_time(d1)
        diff2 = time_util.format_time(d2)
        return (name, plugin_id, country, car_class, car, time, diff1, diff2)

    results = cached_results(champ, rally, cls, 0, raw)

    # convert to full result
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
    results = _filter_results(results, champ, cls, raw)
    return results and _expand_results(list(results))

def _filter_results(results, champ, cls, raw):
    # filter on car class
    results = filter(lambda result: not cls or cls == result[3], results)
    if not raw:
        # filter on our own registered drivers
        plugin_ids = champ.plugin_ids()
        results = filter(lambda result: result[0] in plugin_ids, results)
    return results

def _expand_results(results):
    # append diff to first, diff to prev, position and points to each result
    # position will be equal as long as diff to prev is zero
    first = results[0]
    first_t = first[-1]
    prev_t = first_t
    pos = 1
    points = POINTS[0]
    points_len = len(POINTS)
    for i, result in enumerate(results):
        t = result[-1]
        diff_prev_t = t - prev_t
        if diff_prev_t or i == 0:
            points = POINTS[i] if i < points_len else 0
            pos = i + 1
            pos_s = '%d.' % pos
        else:
            pos_s = '%d=' % pos
        results[i] += (t - first_t, diff_prev_t, pos_s, points)
        prev_t = t
    return results
