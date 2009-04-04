import urllib
import urllib2
import logging
import re
import time_util

#plugin_url = 'http://rallyesim.com/rsrbrlive09/classement_general.asp'
plugin_url = 'http://94.125.163.37/rsrbrlive09/classement_general.asp'

# temporarily get rally results from here, else we get a timeout
tmp_rally_url = 'http://www.xs4all.nl/~rsdi/rfh/'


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

# mmm:ss.hh (hours are not included)
time_regex = re.compile('(\d+):(\d\d)\.(\d\d)')

# all packs not in this dict will have a class equal to first 2 characters of pack
pack_to_class = {
    'GT10_1'    : 'A8',
    'F2000_12_1': 'N1',
    'F2000_12_2': 'N1',
    'F2000_13_1': 'N2',
    'F2000_13_2': 'N2',
    'F2000_14_1': 'N3',
    'F2000_14_2': 'N3',
    }

country_to_code = {
    'pay': 'nl',
    'hog': 'hu',
    'all': 'ge',
    'sui': 'ch',
    }

def parse_car_class(pack):
    return pack_to_class.get(pack) or pack[:2]

def parse_country(country):
    return country_to_code.get(country) or country[:2]

def parse_time(s):
    m = time_regex.match(s)
    if not m:
        return time_util.INVALID_TIME
    return (int(m.group(1)) * 60 + int(m.group(2))) * 100 + int(m.group(3))


def results(name, ss = 0):
    if ss == 0:
        def convert_rally(result):
            plugin_id, country, name, mod, pack, car, time = result
            return (plugin_id, name, parse_country(country), parse_car_class(pack), car, time_util.INVALID_TIME, time_util.INVALID_TIME, parse_time(time))
        convert = convert_rally
        stage = 'All'
        suffix = ''
        regex = all_regex
    else:
        def convert_stage(result):
            plugin_id, country, name, mod, pack, car, split1, split2, time = result
            return (plugin_id, name, parse_country(country), parse_car_class(pack), car, parse_time(split1), parse_time(split2), parse_time(time))
        convert = convert_stage
        stage = str(ss)
        suffix = ' SS' + stage
        regex = stage_regex
    params = { 'cmbNumero': name, 'cmbNumber': stage, 'cmbAfter': 'All', 'Submit': 'Send' }
    try:
        if tmp_rally_url:
            # use different url for now
            try:
                content = urllib2.urlopen(tmp_rally_url + urllib.quote(name) + '/' + urllib.quote(name + suffix) + '.html').read()
            except urllib2.URLError, e:
                if ss == 0:
                    return ()
                content = urllib2.urlopen(plugin_url, data = urllib.urlencode(params)).read()
        else:
            content = urllib2.urlopen(plugin_url, data = urllib.urlencode(params)).read()
        return map(convert, regex.findall(content))
    except urllib2.URLError, e:
        #logging.exception('Could not get results', e)
        return ()

  
