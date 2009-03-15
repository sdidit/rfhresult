import plugins

plugins = { 'RSRBR': plugins.rsrbr, 'RBRTM': plugins.rbrtm }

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
