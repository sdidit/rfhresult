from google.appengine.api import memcache
import plugin.rsrbr
import plugin.rbrtm
import models
import time_util

plugins = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }

def cached_stage_displayable_results(champ, rally, stage):
    key = 'stage_displayable_results_' + rally.name + stage
    results = memcache.get(key)
    if results is None:
        results = stage_displayable_results(champ, rally, stage)
        # do not cache empty results
        if results:
            memcache.add(key, results, 3600)
    return results

def stage_displayable_results(champ, rally, stage):
    def full_result(result):
        plugin_id, t1, t2, t3 = result
        driver = champ.driver_set.filter('plugin_id = ', plugin_id).get()
        split1 = time_util.format_time(t1)
        split2 = time_util.format_time(t2)
        time = time_util.format_time(t3)
        return (driver.member.country, driver.member.name, plugin_id, driver.car_class, driver.car, split1, split2, time)

    results = cached_stage_results(champ, rally, stage)
    
    # convert to full result
    return map(full_result, results)

def cached_stage_results(champ, rally, stage):
    key = 'stage_results_' + rally.name + stage
    results = memcache.get(key)
    if results is None:
        results = stage_results(champ, rally, stage)
        # do not cache empty results
        if results:
            memcache.add(key, results)
    return results

def stage_results(champ, rally, stage):
    results = plugins[champ.plugin].stage_results(rally.name, stage)

    # filter on our own registered drivers
    plugin_ids = set(map(lambda d: d.plugin_id, champ.driver_set))
    return filter(lambda r: r[0] in plugin_ids, results)


def clear_cache():
    memcache.flush_all()
