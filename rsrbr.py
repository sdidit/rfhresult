import urllib
import urllib2
import re
from google.appengine.api import memcache
import rally

url = 'http://rallyesim.com/rsrbrlive09/classement_general.asp'

# plugin_id, country/name, mod/pack, car, split1, split2, time
stage_regex = re.compile( \
    '<td align="right" nowrap class="filets"><b>(\d+)</b></td>\s*' + \
    '<td .*<img src=.*/(\w+)\.jpg .*> (.+)</b></td>\s*' + \
    '<td .*>(.+) - (.+)&nbsp;</td>\s*' + \
    '<td .*>(.+)&nbsp;</td>\s*' + \
    '<td .*>\s*(\S+)\s*&nbsp;\s*</td>\s*' + \
    '<td .*>\s*(\S+)\s*&nbsp;\s*</td>\s*' + \
    '<td .*><b>\s*(\S+)\s*&nbsp;\s*</b></td>')

def convert(result):
    plugin_id, country, name, mod, pack, car, split1, split2, time = result
    return (plugin_id, split1, split2, time)

def stage_results(name, stage):
    key = 'stage_results_' + name + str(stage)
    data = memcache.get(key)
    if data is None:
        params = { 'cmbNumero': name, 'cmbNumber': stage, 'cmbAfter': 'All', 'Submit': 'Send' }
        content = urllib2.urlopen(url, data = urllib.urlencode(params)).read()
        data = map(convert, stage_regex.findall(content))
        memcache.add(key, data, 3600)
    return data


#all_regex = re.compile( \
    #'<td align="right" nowrap class="filets"><b>(\d+)</b></td>\s*' + \
    #'<td .*<img src=.*/(\w+)\.jpg .*> (.+)</b></td>\s*' + \
    #'<td .*>(.+)&nbsp;</td>\s*' + \
    #'<td .*>(.+)&nbsp;</td>\s*' + \
    #'<td .*><b>\s*(.+)\s*&nbsp;\s*</b></td>')

   
#def rally_results(name):
    #params = { 'cmbNumero': name, 'cmbNumber': 'All', 'cmbAfter': 'All', 'Submit': 'Send' }
    #content = urllib2.urlopen(url, data = urllib.urlencode(params)).read()
    #return all_regex.findall(content)
