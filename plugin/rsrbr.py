import urllib
import urllib2
import re

url = 'http://rallyesim.com/rsrbrlive09/classement_general.asp'

# plugin_id, country/name, mod/pack, car, time
#all_regex = re.compile( \
    #'<td align="right" nowrap class="filets"><b>(\d+)</b></td>\s*' + \
    #'<td .*<img src=.*/(\w+)\.jpg .*> (.+)</b></td>\s*' + \
    #'<td .*>(.+)&nbsp;</td>\s*' + \
    #'<td .*>(.+)&nbsp;</td>\s*' + \
    #'<td .*><b>\s*(.+)\s*&nbsp;\s*</b></td>')

# plugin_id, country/name, mod/pack, car, split1, split2, time
stage_regex = re.compile( \
    '<td align="right" nowrap class="filets"><b>(\d+)</b></td>\s*' + \
    '<td .*<img src=.*/(\w+)\.jpg .*> (.+)</b></td>\s*' + \
    '<td .*>(.+) - (.+)&nbsp;</td>\s*' + \
    '<td .*>(.+)&nbsp;</td>\s*' + \
    '<td .*>\s*(\S+)\s*&nbsp;\s*</td>\s*' + \
    '<td .*>\s*(\S+)\s*&nbsp;\s*</td>\s*' + \
    '<td .*><b>\s*(\S+)\s*&nbsp;\s*</b></td>')

time_regex = re.compile('(\d+):(\d\d)\.(\d\d)')


def parse_time(s):
    m = time_regex.match(s)
    if not m:
        return 0
    return (int(m.group(1)) * 60 + int(m.group(2))) * 100 + int(m.group(3))


def convert(result):
    plugin_id, country, name, mod, pack, car, split1, split2, time = result
    return (plugin_id, parse_time(split1), parse_time(split2), parse_time(time))


def stage_results(name, stage):
    params = { 'cmbNumero': name, 'cmbNumber': stage, 'cmbAfter': 'All', 'Submit': 'Send' }
    content = urllib2.urlopen(url, data = urllib.urlencode(params)).read()
    return map(convert, stage_regex.findall(content))

  
#def rally_results(name):
    #params = { 'cmbNumero': name, 'cmbNumber': 'All', 'cmbAfter': 'All', 'Submit': 'Send' }
    #content = urllib2.urlopen(url, data = urllib.urlencode(params)).read()
    #return all_regex.findall(content)
