from google.appengine.api import memcache
import plugin.rsrbr
import plugin.rbrtm
import models
import time_util

plugins = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }

def make_stage_key(rally, stage):
    return 'stage_results_' + rally.name + stage

def make_rally_key(rally):
    return 'rally_results_' + rally.name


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
        plugin_id, t1, t2, t3, d1, d2 = result
        driver = champ.driver_set.filter('plugin_id = ', plugin_id).get()
        split1 = time_util.format_time(t1)
        split2 = time_util.format_time(t2)
        time = time_util.format_time(t3)
        diff1 = time_util.format_time(d1)
        diff2 = time_util.format_time(d2)
        return (driver.member.country, driver.member.name, plugin_id, driver.car_class, driver.car, split1, split2, time, diff1, diff2)

    results = cached_stage_results(champ, rally, stage)
    
    # convert to full result
    return map(full_result, results)

def rally_displayable_results(champ, rally):
    def full_result(result):
        plugin_id, t, d1, d2 = result
        driver = champ.driver_set.filter('plugin_id = ', plugin_id).get()
        time = time_util.format_time(t)
        diff1 = time_util.format_time(d1)
        diff2 = time_util.format_time(d2)
        return (driver.member.country, driver.member.name, plugin_id, driver.car_class, driver.car, time, diff1, diff2)

    results = cached_rally_results(champ, rally)
    
    # convert to full result
    return map(full_result, results)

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
    results = plugins[champ.plugin].stage_results(rally.name, stage)

    # filter on our own registered drivers
    return process_results(champ, results)

def rally_results(champ, rally):
    results = plugins[champ.plugin].rally_results(rally.name)

    return process_results(champ, results)


def process_results(champ, results):
    if not results:
        return results
    results = list(filter_results(results, champ.plugin_ids()))
    first = results[0]
    rlen = len(first)
    first_t = first[rlen - 1]
    prev_t = first_t
    pr = []
    for i, result in enumerate(results):
        t = result[rlen - 1]
        diff_first = t - first_t
        diff_prev = t - prev_t
        prev_t = t
        results[i] = result + (diff_first, diff_prev)
    return results

def filter_results(results, plugin_ids):
    # filter on our own registered drivers
    return filter(lambda result: result[0] in plugin_ids, results)


def clear_cache():
    memcache.flush_all()
