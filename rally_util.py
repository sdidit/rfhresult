from google.appengine.api import memcache
import datetime
import plugin.rsrbr
import plugin.rbrtm
import models
import time_util

PLUGINS = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }
POINTS = range(100, 1, -2)

def _make_results_key(prefix, rally, cls, stage, raw):
    if raw:
        r = '_'
    else:
        r = ''
    if cls:
        return '%s%s_%s_%s_%s' % (r, prefix, rally.name, cls, stage)
    return '%s%s_%s_%s' % (r, prefix, rally.name, stage)

def make_results_key(rally, cls, stage, raw):
    return _make_results_key('results', rally, cls, stage, raw)

def make_displayable_results_key(rally, cls, stage, raw):
    return _make_results_key('displayable_results', rally, cls, stage, raw)

def _make_standings_key(prefix, champ, cls):
    if cls:
        return '%s_%s_%s' % (prefix, champ.name, cls)
    return '%s_%s' % (prefix, champ.name)

def make_standings_key(champ, cls):
    return _make_standings_key('standings', champ, cls)

def make_displayable_standings_key(champ, cls):
    return _make_standings_key('displayable_standings', champ, cls)

def clear_cache():
    memcache.flush_all()


    
def import_rally(rally):
    roadbook = PLUGINS[rally.champ.plugin].roadbook(rally.name)
    if not roadbook:
        return False
    rally_info, stages = roadbook
    start_date, end_date, img_link = rally_info
    if start_date:
        rally.start_date = start_date
    elif not rally.start_date:
        rally.start_date = datetime.today()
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
    
    
def cached_displayable_standings(champ, cls):
    key = make_displayable_standings_key(champ, cls)
    value = memcache.get(key)
    if value is None:
        value = displayable_standings(champ, cls)
        # do not cache empty standings
        if value:
            memcache.add(key, value, 3600)
    return value
    
def displayable_standings(champ, cls):
    def full_standing(standing):
        plugin_id, plist = standing
        driver = champ.get_driver(plugin_id)
        if driver is None:
            return None
        return {'position': plist[-1], 'name': driver.member.name, 'country': driver.member.country, 'plugin_id': driver.plugin_id,
                'rally_points': plist[:-2], 'points': plist[-2]}

    return map(full_standing, cached_standings(champ, cls))

def cached_standings(champ, cls):
    key = make_standings_key(champ, cls)
    value = memcache.get(key)
    if value is None:
        value = standings(champ, cls)
        # do not cache empty standings
        if value:
            memcache.add(key, value, 3600)
    return value
    
def standings(champ, cls):
    points_len = len(POINTS)
    today = datetime.date.today()
    rallies = champ.rally_set.order('start_date')
    count = rallies.count()
    standings = {}
    # calculate driver points for each rally
    for r, rally in enumerate(rallies):
        results = cached_results(champ, rally, cls, 0, False)
        for i, result in enumerate(results):
            plugin_id = result[0]
            points = i < points_len and POINTS[i] or 0
            plist = standings.get(plugin_id) or [0] * count
            plist[r] = points
            standings[plugin_id] = plist
    # calculate total points, including the best relevant rally results only
    # total points are appended to the end of the rally points list
    relevant_rally_count = min(count, champ.relevant_rally_count) if champ.relevant_rally_count > 0 else count
    for plist in standings.values():
        plist.append(sum(sorted(plist, reverse = True)[:relevant_rally_count]))
    # sort on drivers with most total points
    return _expand_standings(sorted(standings.items(), key = lambda entry: entry[1][-1], reverse = True))
        
def _expand_standings(standings):
    # append pos to each entry
    prev_points = -1
    for i, entry in enumerate(standings):
        plist = entry[1]
        points = plist[-1]
        plist.append('%d.' % (i + 1) if points != prev_points else '=')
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

    results = cached_results(champ, rally, cls, stage, raw)
    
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
    return _process_results(champ, cls, PLUGINS[champ.plugin].results(rally.name, stage), raw)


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
    t_idx = len(first) - 1
    first_t = first[t_idx]
    prev_t = first_t
    points = POINTS[0]
    points_len = len(POINTS)
    for i, result in enumerate(results):
        t = result[t_idx]
        diff_prev_t = t - prev_t
        if diff_prev_t or i == 0:
            pos = '%d.' % (i + 1)
            points = POINTS[i] if i < points_len else 0
        else:
            pos = '='
        results[i] += (t - first_t, diff_prev_t, pos, points)
        prev_t = t
    return results
