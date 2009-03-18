import urllib
import urllib2
import logging
import re
import time_util

stage_url = 'http://rallyesim.com/rsrbrlive09/classement_general.asp'

# temporarily get rally results from here, else we get a timeout
rally_url = 'http://www.xs4all.nl/~rsdi/rfh/'


# plugin_id, country/name, mod/pack, car, time
all_regex = re.compile( \
    '<td align="right" nowrap class="filets"><b>(\d+)</b></td>\s*' + \
    '<td .*<img src=.*/(\w+)\.jpg .*> (.+)</b></td>\s*' + \
    '<td .*>(.+) - (.+)&nbsp;</td>\s*' + \
    '<td .*>(.+)&nbsp;</td>\s*' + \
    '<td .*><b>\s*(.+)\s*&nbsp;\s*</b></td>')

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

pack_to_class = {
    'GT10_1'    : 'A8',
    'F2000_12_1': 'N1',
    'F2000_12_2': 'N1',
    'F2000_13_1': 'N2',
    'F2000_13_2': 'N2',
    'F2000_14_1': 'N3',
    'F2000_14_2': 'N3',
    }

def parse_car_class(pack):
    return pack_to_class.get(pack) or pack[:2]

def parse_time(s):
    m = time_regex.match(s)
    if not m:
        return time_util.INVALID_TIME
    return (int(m.group(1)) * 60 + int(m.group(2))) * 100 + int(m.group(3))

def stage_results(name, stage):
    def convert(result):
        plugin_id, country, name, mod, pack, car, split1, split2, time = result
        return (plugin_id, parse_car_class(pack), car, parse_time(split1), parse_time(split2), parse_time(time))
    params = { 'cmbNumero': name, 'cmbNumber': stage, 'cmbAfter': 'All', 'Submit': 'Send' }
    try:
        content = urllib2.urlopen(stage_url, data = urllib.urlencode(params)).read()
        return map(convert, stage_regex.findall(content))
    except urllib2.URLError, e:
        logging.exception('Could not get stage results', e)
        return ()

  
def rally_results(name):
    def convert(result):
        plugin_id, country, name, mod, pack, car, time = result
        return (plugin_id, parse_car_class(pack), car, parse_time(time))
    #params = { 'cmbNumero': name, 'cmbNumber': 'All', 'cmbAfter': 'All', 'Submit': 'Send' }
    #content = urllib2.urlopen(rally_url, data = urllib.urlencode(params)).read()
    try:
        content = urllib2.urlopen(rally_url + urllib.quote(name) + '.html').read()
        return map(convert, all_regex.findall(content))
    except urllib2.URLError, e:
        logging.exception('Could not get rally results', e)
        return ()

def results(name, ss = 0):
    def convert_stage(result):
        plugin_id, country, name, mod, pack, car, split1, split2, time = result
        return (plugin_id, parse_car_class(pack), car, parse_time(split1), parse_time(split2), parse_time(time))
    def convert_rally(result):
        plugin_id, country, name, mod, pack, car, time = result
        return (plugin_id, parse_car_class(pack), car, time_util.INVALID_TIME, time_util.INVALID_TIME, parse_time(time))
    if ss == 0:
        stage = 'All'
        convert = convert_rally
    else:
        stage = str(ss)
        convert = convert_stage
    params = { 'cmbNumero': name, 'cmbNumber': stage, 'cmbAfter': 'All', 'Submit': 'Send' }
    try:
        if ss == 0:
            # use different url for now
            content = urllib2.urlopen(rally_url + urllib.quote(name) + '.html').read()
        else:
            content = urllib2.urlopen(stage_url, data = urllib.urlencode(params)).read()
        return map(convert, stage_regex.findall(content))
    except urllib2.URLError, e:
        logging.exception('Could not get results', e)
        return ()

  
