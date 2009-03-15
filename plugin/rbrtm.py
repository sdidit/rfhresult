import urllib
import urllib2
import re
from google.appengine.api import memcache

#http://rbr.onlineracing.cz/index.php?act=tourmntres2&torid=64fecbcbc69d628cc942bc5690bb1e22&stage=1&splits=1
url = 'http://rbr.onlineracing.cz/index.php?act=tourmntres2'

def stage_results(name, stage):
    return ()
