import urllib
import urllib2
import logging
import re
import lxml.html
import time_util
import tools
from google.appengine.api import urlfetch
from google.appengine.api import memcache
from models import Result, Roadbook, RoadbookStage, STATE_FINISHED, STATE_RETIRED, STATE_SKIPPED, STATE_IN_PROGRESS


TIMEOUT_SECS = 60

domain = 'xiii.rallyesim.com'

url_base = 'http://' + domain + '/'

news_url                 = url_base + 'mod_view.asp' # pass id for specific news item, no id for latest, id=0 for empty (news selector combobox only)

rally_express_url        = url_base + 'results_express.asp'
rally_official_url       = url_base + 'results_rank_rally.asp'    #http://xiii.rallyesim.com/results_rank_rally.asp?rallye=Tank_S_Rally&order=temps%20ASC
rally_official_stage_url = url_base + 'classement_es.asp' #http://xiii.rallyesim.com/classement_es.asp?rallye=Tank_S_Rally&stage=1&order=
rally_live_url           = url_base + 'classement_live.asp'
rally_live_stage_url     = url_base + 'live.asp'
rally_live_index_url     = url_base + 'index_live.asp'
roadbook_url             = url_base + 'roadbook.asp'
public_roadbook_url      = url_base + 'public_index_live.asp'
public_rally_url         = url_base + 'public_classement_live.asp'
public_stage_url         = url_base + 'public_live.asp'

# --- public session ----------------------------------------------------------------------#
#       roadbook: public_roadbook_url + '?rallye=RFH%20EVO%206%20TME%20Cup%20Gravel5'      #
# overall result: public_rally_url    + '?rallye=RFH%20EVO%206%20TME%20Cup%20Gravel5'      #
#   stage result: public_stage_url    + '?rallye=RFH%20EVO%206%20TME%20Cup%20Gravel5&ES=1' #
# -----------------------------------------------------------------------------------------#

# temporarily get express rally results from here, else we get a timeout
tmp_rally_url = None #'http://www.xs4all.nl/~rsdi/rfh/2013/'




# mmm:ss.hh (hours are not included)
time_regex = re.compile('(\d+):(\d\d)\.(\d\d)')

wrc2012_cars = {'Mini WRC', 'VW Polo WRC Concept'}

# all packs not in this dict will have a class equal to first 2 characters of pack
pack_to_class = {
    'A8W'      : 'A8W',
    'RR1'      : 'R1', # does not exist?
    'RR2'      : 'R2',
    'RR3'      : 'R3',
    'S2000'    : 'S2000',
    'S20004S'  : 'S2000',
    'N4S'      : 'S2000',
    'VHC0'     : 'VHC',
    'F200012'  : 'F2000_12',
    'F200013'  : 'F2000_13',
    'F200014'  : 'F2000_14',
    'B'        : 'Group_B',
    'B0'       : 'Group_B',
    'Group_B'  : 'Group_B',
    'Group_H'  : 'Group_H',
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
    'bul': 'bg',
    'cat': 'ct',
    'par': 'py',
    'isr': 'il',
    'bar': 'bb',
    'sri': 'lk',
    'jam': 'jm',
    'equ': 'ec',
    'lit': 'lt',
    'csr': 'cr',
    }

def fetch(url, data = None):
    if data:
        url += '?' + data
    return urlfetch.fetch(url, deadline = TIMEOUT_SECS)

def _decode(s):
    return s.decode('latin-1')


def parse_car_class(pack, car):
    if pack == 'A8W' and car:
        if car.endswith("2011"):
            return pack + '-11'
        if car in wrc2012_cars or car.endswith('2012'):
            return pack + '-12'
        if car.endswith("2013"):
            return pack + '-13'
    return pack_to_class.get(pack) or _decode(pack[:2])

def parse_official_car_class(pack, car):
    if pack == 'A8W-11' or pack == 'A8W-12':
        return pack
    if pack == 'A8' and car:
        if car in wrc2012_cars or car.endswith('2012'):
            return 'A8W-12'
        if car.endswith('2013'):
            return 'A8W-13'
        if 'WRC' in car:
            return 'A8W'
    return pack_to_class.get(pack) or _decode(pack[:2])

def parse_country(country):
    return country_to_code.get(country) or _decode(country[:2])

def parse_time(s):
    m = time_regex.match(s)
    if not m:
        return time_util.INVALID_TIME
    return (int(m.group(1)) * 60 + int(m.group(2))) * 100 + int(m.group(3))

status_dict = { 'finished': STATE_FINISHED, 'retired': STATE_RETIRED, 'skipped': STATE_SKIPPED, 'in progress': STATE_IN_PROGRESS }

def parse_status(status):
    return status_dict.get(status.strip().lower()) or STATE_FINISHED

def parse_official_status(status):
    return STATE_FINISHED if not status or status == '-' else STATE_RETIRED

def official_key(name):
    return 'official_' + name

def official_results(name, ss = 0):
    key = official_key(name)
    official = memcache.get(key)
    if official is not None and not official:
        return
    n = name.replace(' ', '_')
    if ss == 0:
        def convert_rally(result):
            plugin_id, country, name, car, pack, time, status = result
            car = _decode(car)
            return Result(_decode(plugin_id), _decode(name), parse_country(country), parse_official_car_class(pack, car), car,
                          time_util.INVALID_TIME, time_util.INVALID_TIME, parse_time(time),
                          0, parse_official_status(status))

        convert = convert_rally
        url = '%s?rallye=%s&where=&order=%s' % (rally_official_url, n, urllib.quote('temps ASC'))
        # plugin_id, country/name, car, pack, time
        regex = re.compile(
            '<tr .*>\s*' +
            '<td .*</td>\s*' +
            '<td .*<b>(\d+)</b>&nbsp;</font></td>\s*' +
            '<td .*<b><img src=.*/(\w+)\.jpg .*> (.+)</b></font><br><font color="#000000" size="1">&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(.+)</font></td>\s*' +
            '<td .*>\s*.*\s*</font></td>\s*' +
            '<td .*>\s*.*\s*</font></td>\s*' +
            '<td .* size="1"><b>(.+)</b>\s*.*\\s*</font></td>\s*' +
            '<td .*class="blackredlink">([0-9:\.]+)</a>.*</td>\s*' +
            '<td .*&nbsp;\s*.*</td>\s*' +
            '<td .*&nbsp;\s*.*</td>\s*' +
            '<td .*</td>\s*' +
            '<td .*</td>\s*' +
            '<td .*</td>\s*' +
            '<td .* size="1">(.+)<.*</td>')
    else:
        # plugin_id, country/name, mod/pack, car, split1, split2, time
        def convert_stage(result):
            plugin_id, country, name, mod, pack, car, split1, split2, time = result
            status = 'finished' # todo
            car = _decode(car)
            return Result(_decode(plugin_id), _decode(name), parse_country(country), parse_car_class(pack, car), car,
                          parse_time(split1), parse_time(split2), parse_time(time),
                          0, parse_status(status))

        convert = convert_stage
        stage = str(ss)
        url = '%s?rallye=%s&stage=%s&order=' % (rally_official_stage_url, n, stage)
        # plugin_id, country/name, mod/pack, car, split1, split2, time
        regex = re.compile(
            '<tr>\s*' +
            '<td align="center" nowrap class="filets"><font size="1"><b>\d+</b></font></td>\s*' +
            '<td align="right" nowrap class="filets"><font size="1"><b>(\d+)</b></font></td>\s*' +
            '<td align="left" nowrap class="filets"><font size="1"><b><img src=.*/(\w+)\.jpg .*> (.+)</b></font></td>\s*' +
            '<td align="center" nowrap class="filets"><font size="1">(.+) - (.+)&nbsp;\s*</font></td>\s*' +
            '<td align="center" nowrap class="filets"><font size="1">(.+)&nbsp;\s*</font></td>\s*' +
            '<td align="center" nowrap class="filets">\s*<font size="1">([\d:\.]+)&nbsp;\s*</font></td>\s*' +
            '<td align="center" nowrap class="filets">\s*<font size="1">([\d:\.]+)&nbsp;\s*</font></td>\s*' +
            '<td align="center" nowrap class="filets"><font size="1"><b>([\d:\.]+)\s*&nbsp;</b></font></td>')
    try:
        result = fetch(url)
        if result.status_code != 200:
            logging.error('Could not get results: http error ' + str(result.status_code))
            return ()
        content = result.content
#        content = urllib2.urlopen(url).read()
        results = map(convert, regex.findall(content))
        memcache.add(key, len(results) > 0, 300)
        return results
    except:
        logging.exception('Could not get results')
        return ()

def full_results_url(name, ss = 0):
    return express_url(name, ss)

def express_url(name, ss = 0):
    stage = str(ss) if ss else 'All'
    params = { 'cmbNumero': name, 'cmbNumber': stage, 'cmbAfter': 'All', 'Submit': 'Send' }
    return rally_express_url + '?' + urllib.urlencode(params)

    
def express_results(name, ss = 0):
    if ss == 0:
        def convert_rally(result):
            plugin_id, country, name, car, group, cls, time, status = result
            pack = group + cls
            car = _decode(car)
            return Result(_decode(plugin_id), _decode(name), parse_country(country), parse_car_class(pack, car), car,
                          time_util.INVALID_TIME, time_util.INVALID_TIME, parse_time(time),
                          0, parse_official_status(status))

        convert = convert_rally
        # plugin_id, country/name, car, group, class, time
        regex = re.compile(
            '<tr .*>\s*' +
            '<td .*>.*</td>\s*' +
            '<td .*><b>(\d+)</b>.*</td>\s*' +
            '<td .*><img src=.*/(\w+)\.jpg .*> (.+)</b>.*</td>\s*' +
            '<td .*>(.+)&nbsp;.*</td>\s*' +
            '<td .*>(.+)&nbsp;.*</td>\s*' +
            '<td .*>(.+)&nbsp;.*</td>\s*' +
            '<td .*><b>\s*(.+)\s*&nbsp;\s*</b>.*</td>\s*' +
            '<td .*>\s*.*</td>\s*' +
            '<td .*>\s*.*</td>\s*' +
            '<td .*>\s*(.*)</font></td>')
    else:
        def convert_stage(result):
            plugin_id, country, name, car, group, cls, split1, split2, time, status = result
            pack = group + cls
            car = _decode(car)
            return Result(_decode(plugin_id), _decode(name), parse_country(country), parse_car_class(pack, car), car,
                          parse_time(split1), parse_time(split2), parse_time(time),
                          0, parse_status(status))

        convert = convert_stage
        # plugin_id, country/name, car, group, class, split1, split2, time, diff first, diff prev, status
        regex = re.compile(
            '<tr .*>\s*' +
            '<td .*>.*</td>\s*' +
            '<td .*><b>(\d+)</b>.*</td>\s*' +
            '<td .*><img src=.*/(\w+)\.jpg .*> (.+)</b>.*</td>\s*' +
            '<td .*>(.+)&nbsp;.*</td>\s*' +
            '<td .*>(.+)&nbsp;.*</td>\s*' +
            '<td .*>(.+)&nbsp;.*</td>\s*' +
            '<td .*>\s*(\S*)&nbsp;\s*.*</td>\s*' +
            '<td .*>\s*(\S*)&nbsp;\s*.*</td>\s*' +
            '<td .*>\s*(\S*)&nbsp;\s*.*</td>\s*' +
            '<td .*>\s*.*</td>\s*' +
            '<td .*>\s*.*</td>\s*' +
            '<td .*>\s*([\w ]+)</font></td>')
    
    try:
        content = ()
        if ss == 0 and tmp_rally_url:
            # use different url for now
            try:
                suffix = (' SS' + str(ss)) if ss else ''
                content = urllib2.urlopen(tmp_rally_url + urllib.quote(name + suffix) + '.html').read()
            except Exception, e:
                logging.exception('Could not get results from tmp url: ' + str(e))
        if not content:
            result = fetch(express_url(name, ss))
            if result.status_code != 200:
                logging.error('Could not get results: http error ' + str(result.status_code))
                return ()
            content = result.content
        results = regex.findall(content)
        logging.info('Results length = ' + str(len(results))) 
        return map(convert, results)
    except Exception, e:
        logging.exception('Could not get results: ' + str(e))
        return ()

def single_public_rally_result(rally, session):
    car = rally.champ.fixed_car
    pack = car and rally.champ.car_classes[0]

    def convert(result):
        plugin_id, country, name, time = result
        return Result(_decode(plugin_id), _decode(name), parse_country(country), pack, car,
                      time_util.INVALID_TIME, time_util.INVALID_TIME, parse_time(time),
                      session)

    # plugin_id, country/name, time, diff_leader, diff_prev
    regex = re.compile(
        '<tr .*>\s*' +
        '<td .*>.+ size="1">\d+&nbsp;&nbsp;</font></b></td>\s*' +
        '<td .*>.+ size="1"><b>(\d+)</b></font></td>\s*' +
        '<td .*>.+ size="1"><b><img src=.*/(\w+)\.jpg .*> (.+)&nbsp;</b></font></td>\s*' +
        '<td .*>.+ size="1">([0-9:\.]+)</font></td>\s*')
    rally_name = rally.get_import_name(session)
    url = '%s?rallye=%s' % (public_rally_url, urllib.quote(rally_name))

    try:
        content = urllib2.urlopen(url).read()
        return map(convert, regex.findall(content))

    except:
        logging.exception('Could not get results')
        return ()

def single_public_stage_result(rally, session, ss):
    def convert(result):
        plugin_id, country, name, mod, pack, car, split1, split2, time, status = result
        car = _decode(car)
        return Result(_decode(plugin_id), _decode(name), parse_country(country), parse_car_class(pack, car), car,
                      parse_time(split1), parse_time(split2), parse_time(time),
                      session, parse_status(status))

    # plugin_id, country/name, mod/pack, car, split1, split2, time, diff leader, diff prev, status
    regex = re.compile(
        '<tr .*>\s*' +
        '<td .*>.+</td>\s*' +
        '<td .*>.+<b>(\d+)</b>.+</td>\s*' +
        '<td .*>.+<b><img src=.*/(\w+)\.jpg .*> (.+)</b>.+</td>\s*' +
        '<td .*>.+ size="1">(.*) ?- ?(.*)&nbsp;\s*</font></td>\s*' +
        '<td .*>.+ size="1">(.+)&nbsp;\s*</font></td>\s*' +
        '<td .*>.+ size="1">\s*([\d:\.]*)&nbsp;</font></td>\s*' +
        '<td .*>.+ size="1">\s*([\d:\.]*)&nbsp;</font></td>\s*' +
        '<td .*>.+ size="1"><b>\s*([\d:\.]+)\s*&nbsp;</b></font></td>\s*' +
        '<td .*>.+ size="1">\s*[\d:\.\+\-]+\s*</font></td>\s*' +
        '<td .*>.+ size="1">\s*[\d:\.\+\-]+\s*</font></td>\s*' +
        '<td .*>.+ size="1">\s*([\w ]+)\s*</font></td>')
    rally_name = rally.get_import_name(session)
    url = '%s?rallye=%s&ES=%s' % (public_stage_url, urllib.quote(rally_name), ss)

    try:
        content = urllib2.urlopen(url).read()
        results = regex.findall(content)
        return map(convert, results)

    except:
        logging.exception('Could not get results')
        return ()

def single_public_result(rally, session, ss):
    if ss == 0:
        return single_public_rally_result(rally, session)
    else:
        return single_public_stage_result(rally, session, ss)

def merge_first_result(final_result, result):
    for r in result:
        pid = r.plugin_id
        # first session done by driver is the one that counts, no retries
        if pid not in final_result:
            final_result[pid] = r

def merge_last_result(final_result, result):
    for r in result:
        pid = r.plugin_id
        # last session done by driver is the one that counts
        final_result[pid] = r

def merge_best_result(final_result, result):
    for r in result:
        pid = r.plugin_id
        # best session done by driver is the one that counts
        old_result = final_result.get(pid)
        if old_result is None or old_result.t3 > r.t3:
            final_result[pid] = r

def public_results(rally, ss = 0):
    if rally.session_count <= 1:
        return single_public_result(rally, 0, ss)
    final_result = {}
    if rally.is_use_first_result():
        merge = merge_first_result
    elif rally.is_use_last_result():
        merge = merge_last_result
    else:
        merge = merge_best_result
    for session in range(1, rally.session_count + 1):
        result = single_public_result(rally, session, ss)
        merge(final_result, result)

    # public overall result lacks pack and car (unless there's a fixed car), get it from first stage result
    if ss == 0 and not rally.champ.fixed_car:
        session_ss1_results = {} # cache
        for pid, r in final_result.iteritems():
            if not r.car:
                ss1_result = session_ss1_results.get(r.session)
                if ss1_result is None:
                    raw_ss1_result = single_public_stage_result(rally, r.session, 1)
                    ss1_result = {}
                    for ss1_r in raw_ss1_result:
                        ss1_result[ss1_r.plugin_id] = ss1_r
                    session_ss1_results[r.session] = ss1_result
                ss1_driver_result = ss1_result.get(pid)
                if ss1_driver_result:
                    r.car = ss1_driver_result.car
                    r.car_class = ss1_driver_result.car_class

    return sorted(final_result.values())


def results(rally, ss = 0):
    if rally.champ.is_official():
        return official_results(rally.get_import_name(), ss)
    if rally.champ.is_unofficial():
        return express_results(rally.get_import_name(), ss)
    if rally.champ.is_public():
        return public_results(rally, ss)
    return ()


def live_results(rally, ss = 0):
    if rally.champ.is_public():
        return public_results(rally, ss)

    name = rally.get_import_name()
    if rally.leg_count > 1:
        leg_name = '%s Leg %s' % (name, rally.get_leg_for_stage(ss))
    else:
        leg_name = name
    ss_count = rally.stage_count
    params = '?rallye=%s&numero=0&view=x&LiveES=%s&c=%s' % (urllib.quote(leg_name), ss_count, ss_count)
    #'http://rscenter.rallyesim.com/rsrbrlive09/live.asp?pseudo=sdi&numero=1972&rallye=Paradigit_ELE_Rally_Leg_2&ES=9&pays=3&voiture=Subaru Impreza WRC 2007&PM=Tarmac Mod - A8W-07&view=sdi'

    if ss == 0:
        # plugin_id, country/name, car, group, class, time
        def convert_rally(result):
            plugin_id, country, name, mod, pack, car, time = result
            car = _decode(car)
            return Result(_decode(plugin_id), _decode(name), parse_country(country), parse_car_class(pack, car), car,
                          time_util.INVALID_TIME, time_util.INVALID_TIME, parse_time(time))

        convert = convert_rally
        url = rally_live_url + params

        # plugin_id, country/name, mod/pack, car, time
        regex = re.compile(
            '<tr .*>\s*' +
            '<td align="right" nowrap class="boutonclass"><font size="1"><b>\d+</b></font></td>\s*' +
            '<td align="right" nowrap="nowrap" class="boutonclass"><font size="1"><b>\s*.*\s*</b></font></td>\s*' +
            '<td align="right" nowrap class="filets"><font color="#[\dA-F]+" size="1"><b>(\d+)</b></font></td>\s*' +
            '<td align="left" nowrap class="filets"><font color="#[\dA-F]+" size="1"><b><img src=.*/(\w+)\.jpg .*> (.+)</b></font></td>\s*' +
            '<td align="center" nowrap class="filets"><font color="#[\dA-F]+" size="1">(.+) - (.+)&nbsp;</font></td>\s*' +
            '<td align="center" nowrap class="filets"><font color="#[\dA-F]+" size="1">(.+)&nbsp;</font></td>\s*' +
            '<td align="center" nowrap class="filets"><font color="#[\dA-F]+" size="1"><b>([0-9:\.]+)</b></font></td>\s*')
    else:
        # plugin_id, country/name, mod/pack, car, split1, split2, time
        def convert_stage(result):
            plugin_id, country, name, mod, pack, car, split1, split2, time = result
            status = 'finished' # todo
            car = _decode(car)
            return Result(_decode(plugin_id), _decode(name), parse_country(country), parse_car_class(pack, car), car,
                          parse_time(split1), parse_time(split2), parse_time(time),
                          0, parse_status(status))
        convert = convert_stage
        params += '&ES=%s' % rally.get_stagenr_in_leg(ss)
        url = rally_live_stage_url + params

        # plugin_id, country/name, mod/pack, car, split1, split2, time
        regex = re.compile(
            '<tr .*>\s*' +
            '<td align="right" nowrap class="boutonclass"><font size="1"><b>\d+&nbsp;&nbsp;</b></font></td>\s*' +
            '<td align="right" nowrap class="filets"><font color="#[\dA-F]+" size="1"><b>(\d+)</b></font></td>\s*' +
            '<td align="left" nowrap class="filets"><font color="#[\dA-F]+" size="1"><b><img src=.*/(\w+)\.jpg .*> (.+)</b></font></td>\s*' +
            '<td align="center" class="filets"><font color="#[\dA-F]+" size="1">(.+) - (.+)&nbsp;\s*</font></td>\s*' +
            '<td align="center" class="filets"><font color="#[\dA-F]+" size="1">(.+)&nbsp;\s*</font></td>\s*' +
            '<td align="center" nowrap class="filets">\s*<font color="#[\dA-F]+" size="1">\s*([\d:\.]+)&nbsp;</font></td>\s*' +
            '<td align="center" nowrap class="filets">\s*<font color="#[\dA-F]+" size="1">\s*([\d:\.]+)&nbsp;</font></td>\s*' +
            '<td align="center" nowrap class="filets">\s*<font color="#[\dA-F]+" size="1"><b>\s*([\d:\.]+)\s*&nbsp;</b></font></td>')
    try:
        content = urllib2.urlopen(url).read()
        results = map(convert, regex.findall(content))
        return results
    except:
        logging.exception('Could not get results')
        return ()


def parse_roadbook(html):
    doc = lxml.html.fromstring(html)

    img_elems = doc.cssselect('table:nth-child(3) img')
    img_link = img_elems[0].get('src') if img_elems else None

    sdate = None
    edate = None
    week_elems = doc.cssselect("i:contains('Week :') b")
    if week_elems:
        week = int(week_elems[-1].text)
        year = 2012 if week >= 51 else 2013
        sdate, edate = time_util.week_boundaries(year, week)

    stage_elems = tools.grouper(9, doc.cssselect('.filets .filets font'))
    def convert_stage(e):
        v = [i.text_content().strip(u' \xa0') for i in e]
        stage_name = u'%s %s' % (v[2], v[4])
        rbr_stage_name = v[2]
        mod = v[3]
        if mod.lower().endswith(' mod'):
            mod = mod[:-4]
        weather = v[5]
        wear = v[6]
        grip = v[7]
        time_of_day = v[8]
        nr_in_leg = None
        tyre_change = None
        return RoadbookStage(stage_name, rbr_stage_name, mod, weather, tyre_change, time_of_day.capitalize(), nr_in_leg, wear, grip)
    stages = [convert_stage(e) for e in stage_elems]

    leg_elems = doc.cssselect('tr:nth-child(3) .filets b')
    leg_stages = {int(i.text_content()) - 1 for i in leg_elems}
    li = 1
    for i, stage in enumerate(stages):
        if i in leg_stages:
            li = 1
        stage.nr_in_leg = li
        li += 1

    service_elems = doc.cssselect("tr:contains('SERVICE PARK') + tr .filets b")
    tyre_stages = leg_stages | {int(i.text_content()) - 1 for i in service_elems}
    for i, stage in enumerate(stages):
        stage.tyre_change = i in tyre_stages

    return Roadbook(None, sdate, edate, img_link, stages)


def roadbook(name):
    roadbook = None
    if name:
        try:
            content = urllib2.urlopen(roadbook_url + '?rallye=' + urllib.quote(name)).read()
            roadbook = parse_roadbook(content)
        except:
            logging.exception('Could not get roadbook')
    return roadbook


def roadbook2(name, legs):
    roadbook = None
    return roadbook

def roadbook_public(name, session_count):
    roadbook = None
    if name:
        for s in range(0, session_count + 1):
            try:
                n = s and name + str(s) or name
                content = urllib2.urlopen(public_roadbook_url + '?rallye=' + urllib.quote(n)).read()
                # todo: public session uses different roadbook format
                rb = parse_roadbook(content)
                roadbook = rb
                if roadbook:
                    # todo: parse start/end date: (\d\d)/(\d\d)/(\d\d\d\d)\s+\d\d?:\d\d:\d\d
#                    if roadbook.sdate is None:
#                        first_stage = roadbook.stages[0]
#                        roadbook.sdate = datetime.date(int(first_stage[-1]), int(first_stage[-2]), int(first_stage[-3]))
#                    if roadbook.edate is None:
#                        last_stage = roadbook.stages[-1]
#                        roadbook.edate = datetime.date(int(last_stage[-1]), int(last_stage[-2]), int(last_stage[-3]))
                    break
            except:
                logging.exception('Could not get roadbook')
                pass
    return roadbook

def race_checks():
    """(url, [(rally_name, [driver id, ...]), ...])"""
    data = urllib.urlopen(news_url).read()
    results = re.findall('style="color:  darkblue;">([^<]+)</span></span></span><br>([^<&]+)(?:&nbsp;|<)??', data)
    
    def convert(result):
        def get_nr(driver):
            driver = driver.strip()
            if driver:
                m = re.search('(\d+)', driver)
                if m:
                    return m.group(1)
            return None
        rally, checks = result
        drivers = checks.split('/')
        return rally, filter(lambda nr: nr is not None, map(get_nr, drivers))
    
    results = map(convert, results)
    item_url = news_url
    m = re.search(r'itemid: #(\d+)', data)
    if m:
        item_url += '?id=%s' % m.group(1)
    return item_url, results


def parse_roadbook_csv(f):
    return None
