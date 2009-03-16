from google.appengine.api import memcache
import plugin.rsrbr
import plugin.rbrtm
import models

plugins = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }

def cached_stage_results(champ, rally, stage):
    key = 'stage_results_' + rally.name + stage
    results = memcache.get(key)
    if results is None:
        results = stage_results(champ, rally, stage)
        # do not cache empty results
        if results:
            memcache.add(key, results, 3600)
    return results


def stage_results(champ, rally, stage):
    results = plugins[champ.plugin].stage_results(rally.name, stage)

    # filter on our own registered drivers
    plugin_ids = set(map(lambda d: d.plugin_id, champ.driver_set))
    filtered_results = filter(lambda r: r[0] in plugin_ids, results)

    def full_result(result):
        plugin_id, split1, split2, time = result
        driver = champ.driver_set.filter('plugin_id = ', plugin_id).get()
        return (driver.member.country, driver.member.name, plugin_id, driver.car_class, driver.car, split1, split2, time)

    # convert to full result
    return map(full_result, filtered_results)


def clear_cache():
    memcache.flush_all()
