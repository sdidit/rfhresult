import plugin.rsrbr
import plugin.rbrtm

plugins = { 'RSRBR': plugin.rsrbr, 'RBRTM': plugin.rbrtm }

def stage_results(champ, rally, ss):
    return plugins[champ.plugin].stage_results(rally.name, ss)


#class Result(object):
    #plugin_id
    #split1
    #split2
    #time
    #country
    #name
    #car
    #mod
    #pack
