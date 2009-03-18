from google.appengine.api import memcache
import plugin.rsrbr
import plugin.rbrtm
import models
import time_util

PLUGINS = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }
RESULT_TAGS = ('country', 'member', 'plugin_id', 'car_class', 'car', 'split1', 'split2', 'time', 'diff_first', 'diff_prev')


def make_stage_key(rally, stage):
    return 'stage_results_' + rally.name + stage

def make_rally_key(rally):
    return 'rally_results_' + rally.name

def clear_cache():
    memcache.flush_all()

    
def cached_stage_displayable_results(champ, rally, stage):
    key = 'stage_displayable_results_' + rally.name + stage
    results = memcache.get(key)
    if results is None:
        results = stage_displayable_results(champ, rally, stage)
        # do not cache empty results
        if results:
            memcache.add(key, results, 3600)
    return results

def cached_rally_displayable_results(champ, rally):
    key = 'rally_displayable_results_' + rally.name
    results = memcache.get(key)
    if results is None:
        results = rally_displayable_results(champ, rally)
        # do not cache empty results
        if results:
            memcache.add(key, results, 3600)
    return results

def stage_displayable_results(champ, rally, stage):
    def full_result(result):
        plugin_id, car_class, car, t1, t2, t3, d1, d2 = result
        driver = champ.get_driver(plugin_id, car_class)
        split1 = time_util.format_time(t1)
        split2 = time_util.format_time(t2)
        time = time_util.format_time(t3)
        diff1 = time_util.format_time(d1)
        diff2 = time_util.format_time(d2)
        return _result_to_dict(driver.member.country, driver.member.name, plugin_id, car_class, car, split1, split2, time, diff1, diff2)

    results = cached_stage_results(champ, rally, stage)
    
    # convert to full result
    return map(full_result, results)

def rally_displayable_results(champ, rally):
    def full_result(result):
        plugin_id, car_class, car, t, d1, d2 = result
        driver = champ.get_driver(plugin_id, car_class)
        split1 = time_util.format_time(time_util.INVALID_TIME)
        split2 = time_util.format_time(time_util.INVALID_TIME)
        time = time_util.format_time(t)
        diff1 = time_util.format_time(d1)
        diff2 = time_util.format_time(d2)
        return _result_to_dict(driver.member.country, driver.member.name, plugin_id, car_class, car, split1, split2, time, diff1, diff2)

    results = cached_rally_results(champ, rally)
    
    # convert to full result
    return map(full_result, results)

def _result_to_dict(*result):
    return dict(zip(RESULT_TAGS, result))

def cached_stage_results(champ, rally, stage):
    key = make_stage_key(rally, stage)
    results = memcache.get(key)
    if results is None:
        results = stage_results(champ, rally, stage)
        # do not cache empty results
        if results:
            memcache.add(key, results)
    return results

def cached_rally_results(champ, rally):
    key = make_rally_key(rally)
    results = memcache.get(key)
    if results is None:
        results = rally_results(champ, rally)
        # do not cache empty results
        if results:
            memcache.add(key, results)
    return results

def stage_results(champ, rally, stage):
    results = PLUGINS[champ.plugin].stage_results(rally.name, stage)
    return _process_results(champ, results)

def rally_results(champ, rally):
    results = PLUGINS[champ.plugin].rally_results(rally.name)
    return _process_results(champ, results)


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
