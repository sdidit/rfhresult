from google.appengine.api import memcache
import datetime
import plugin.rsrbr
import plugin.rbrtm
import models
import time_util

PLUGINS = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }
RESULT_TAGS = ('country', 'member', 'plugin_id', 'car_class', 'car', 'split1', 'split2', 'time', 'diff_first', 'diff_prev')
POINTS = range(100, 1, -2)

def make_results_key(rally, stage):
    return 'results_%s_%s' % (rally.name, stage)

def clear_cache():
    memcache.flush_all()

    
def cached_displayable_standings(champ):
    key = 'displayable_standings_%s' % champ.name
    value = memcache.get(key)
    if value is None:
        value = displayable_standings(champ)
        # do not cache empty standings
        if value:
            memcache.add(key, value)
    return value
    
def displayable_standings(champ):
    def full_standing(standing):
        plugin_id, points = standing
        driver = champ.get_driver(plugin_id)
        if driver is None:
            return None
        return {'name': driver.member.name, 'country': driver.member.country, 'plugin_id': driver.plugin_id, 'points': points}
    return map(full_standing, cached_standings(champ))

def cached_standings(champ):
    key = 'standings_%s' % champ.name
    value = memcache.get(key)
    if value is None:
        value = standings(champ)
        # do not cache empty standings
        if value:
            memcache.add(key, value)
    return value
    
def standings(champ):
    rallies = champ.rally_set.filter('end_date < ', datetime.date.today())
    standings = {}
    for rally in rallies:
        results = cached_results(champ, rally, 0)[:len(POINTS)]
        for i, result in enumerate(results):
            plugin_id = result[0]
            cur = standings.get(plugin_id) or 0
            cur += POINTS[i]
            standings[plugin_id] = cur
    return sorted(standings.items(), key = lambda entry: entry[1], reverse = True)
        
    
def cached_displayable_results(champ, rally, stage):
    key = 'displayable_results_%s_%s' % (rally.name, stage)
    value = memcache.get(key)
    if value is None:
        value = displayable_results(champ, rally, stage)
        # do not cache empty results
        if value:
            memcache.add(key, value, 3600)
    return value

def displayable_results(champ, rally, stage):
    def full_result(result):
        plugin_id, car_class, car, t1, t2, t3, d1, d2 = result
        driver = champ.get_driver(plugin_id)
        if driver is None:
            return None
        split1 = time_util.format_time(t1)
        split2 = time_util.format_time(t2)
        time = time_util.format_time(t3)
        diff1 = time_util.format_time(d1)
        diff2 = time_util.format_time(d2)
        return _result_to_dict(driver.member.country, driver.member.name, plugin_id, car_class, car, split1, split2, time, diff1, diff2)

    results = cached_results(champ, rally, stage)
    
    # convert to full result
    return filter(lambda d: d is not None, map(full_result, results))


def _result_to_dict(*result):
    return dict(zip(RESULT_TAGS, result))

def cached_results(champ, rally, stage):
    key = make_results_key(rally, stage)
    value = memcache.get(key)
    if value is None:
        value = results(champ, rally, stage)
        # do not cache empty results
        if value:
            memcache.add(key, value)
    return value


def results(champ, rally, stage):
    return _process_results(champ, PLUGINS[champ.plugin].results(rally.name, stage))


def _process_results(champ, results):
    results = _filter_results(results, champ.plugin_ids())
    return results and _expand_results_with_diff(list(results))

def _filter_results(results, plugin_ids):
    # filter on our own registered drivers
    return filter(lambda result: result[0] in plugin_ids, results)

def _expand_results_with_diff(results):
    # append diff to first and diff to prev to each result
    first = results[0]
    t_idx = len(first) - 1
    first_t = first[t_idx]
    prev_t = first_t
    for i, result in enumerate(results):
        t = result[t_idx]
        results[i] += (t - first_t, t - prev_t)
        prev_t = t
    return results
