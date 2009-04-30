import urllib
import urllib2
import logging
import re
import datetime
import time_util

#domain = 'rallyesim.com'
#domain = '94.125.163.37'
domain = 'www.rallyesim.eu'
url_base = 'http://' + domain + '/rsrbrlive09/'
plugin_url = url_base + 'classement_general.asp'
roadbook_list_url = url_base + 'roadbook_view.asp'
roadbook_url = url_base + 'mod_select_roadbook.asp'
roadbook2_url = url_base + 'roadbook.asp'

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

# rally nr, rbr stage name, mod, weather, tyre change, night
roadbook2_regex = re.compile( \
    '<tr bgcolor="#700000" class="filets">\s*' + \
    '<td align="right" class="boutonclass"><font size="1">(\d+)&nbsp;&nbsp;</font></td>\s*' + \
    '<td class="filets"><font size="1"><[^<>]+>&nbsp;[^<>]+</font></td>\s*' + \
    '<td class="filets"><font size="1">([^<>]+)</font></td>\s*' + \
    '<td class="filets"><font size="1">([^<>]+)</font></td>\s*' + \
    '<td class="filets"><font size="1">([^<>]+)</font></td>\s*' + \
    '<td class="filets"><font size="1">([^<>]+)</font></td>\s*' + \
    '<td class="filets"><font size="1">([^<>]+)</font></td>\s*' + \
    '</tr>')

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
    'all': 'de',
    'sui': 'ch',
    'dan': 'dk',
    'por': 'pt',
    'cri': 'hr',
    'thq': 'cz',
    'mad': 'mg',
    'and': 'ad',
    'mex': 'mx',
    'pol': 'pl',
    'tur': 'tr',
    'maq': 'mq',
    'slv': 'si',
    'eta': 'us',
    'gra': 'uk',
    'sue': 'se',
    'let': 'lv',
    }

def _decode(s):
    return s.decode('latin-1')


def parse_car_class(pack):
    return pack_to_class.get(pack) or _decode(pack[:2])

def parse_country(country):
    return country_to_code.get(country) or _decode(country[:2])

def parse_time(s):
    m = time_regex.match(s)
    if not m:
        return time_util.INVALID_TIME
    return (int(m.group(1)) * 60 + int(m.group(2))) * 100 + int(m.group(3))


def results(name, ss = 0):
    if ss == 0:
        def convert_rally(result):
            plugin_id, country, name, mod, pack, car, time = result
            return (_decode(plugin_id), _decode(name), parse_country(country), parse_car_class(pack), _decode(car), time_util.INVALID_TIME, time_util.INVALID_TIME, parse_time(time))
        convert = convert_rally
        stage = 'All'
        suffix = ''
        regex = all_regex
    else:
        def convert_stage(result):
            plugin_id, country, name, mod, pack, car, split1, split2, time = result
            return (_decode(plugin_id), _decode(name), parse_country(country), parse_car_class(pack), _decode(car), parse_time(split1), parse_time(split2), parse_time(time))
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
            except Exception, e:
                if ss == 0:
                    return ()
                content = urllib2.urlopen(plugin_url, data = urllib.urlencode(params)).read()
        else:
            content = urllib2.urlopen(plugin_url, data = urllib.urlencode(params)).read()
        return map(convert, regex.findall(content))
    except Exception, e:
        #logging.exception('Could not get results', e)
        return ()

    
def roadbook(name):
    roadbook = ()
    if name:
        try:
            def convert_stage(stage):
                stage_name, rbr_stage_name, mod, weather, time_of_day = stage
                return (_decode(stage_name), _decode(rbr_stage_name), _decode(mod), _decode(weather), None, _decode(time_of_day).capitalize())

            # find id
            content = urllib2.urlopen(roadbook_list_url).read()
            rallies = re.findall('<option value="([1-9]\d*)">(.*) \(.*\) .*</option>', content)
            for nr, rally in rallies:
                if _decode(rally) == name:
                    # now nr is the roadbook id
                    content = urllib2.urlopen(roadbook_url + '?id=' + nr).read()
                    m = re.search('<img src=\'\s*(.+)\s*\' border=\'0\'>', content)
                    img_link = m.group(1) if m else ''
                    m = re.search('<br>From\s+(\d\d)-(\d\d)\s+to\s+(\d\d)-(\d\d)\s*-\s*(\d\d\d\d)\s*<br>', content)
                    if m:
                        sday, smon, eday, emon, year = m.groups()
                        sdate = datetime.date(int(year), int(smon), int(sday))
                        edate = datetime.date(int(year), int(emon), int(eday))
                        if sdate > edate:
                            sdate = datetime.date(int(year) + 1, int(smon), int(sday))
                    else:
                        sdate = None
                        edate = None
                    stages = re.findall('<br>\s*ES\s*:\s*\d+\s*<span style=" font-style: italic;">\s*([^\t<]+)\s*</span> /\s*([\w/ ]+)\t /\t(\w+)\t Mod / \t(\w+)\s*(?:/\s*(\w+)\s*)?', content)
                    roadbook = ((sdate, edate, img_link), map(convert_stage, stages))
                    break;
        except Exception, e:
            #logging.exception('Could not get roadbook', e)
            pass
    return roadbook


def roadbook2(name):
    roadbook = ()
    if name:
        try:
            def convert_stage(stage):
                # rally nr, rbr stage name, mod, weather, tyre change, night
                nr, rbr_stage_name, mod, weather, tyre_change, night = stage
                return (None, _decode(rbr_stage_name), _decode(mod), _decode(weather), tyre_change == 'True', 'Night' if night == 'True' else 'Day')

            content = urllib2.urlopen(roadbook2_url + '?rallye=' + urllib.quote(name)).read()
            stages = re.findall(roadbook2_regex, content)
            roadbook = (None, map(convert_stage, stages))
        except Exception, e:
            #logging.exception('Could not get roadbook', e)
            pass
    return roadbook
