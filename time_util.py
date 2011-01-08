from datetime import tzinfo, timedelta, datetime

INVALID_TIME = -99999999

SECS_IN_MINUTE = 60
MINS_IN_HOUR   = 60
HOURS_IN_DAY   = 24
SECS_IN_HOUR   = SECS_IN_MINUTE * MINS_IN_HOUR
SECS_IN_DAY    = SECS_IN_HOUR * HOURS_IN_DAY


def format_date(d):
    return d.strftime("%d-%b-%Y")

def format_date_short(d):
    return d.strftime("%d/%m")

def format_time(t):
    # 123:45.67
    if t == INVALID_TIME:
        return '--:--.--'
    return '%02d:%02d.%02d' % (t / 6000, (t % 6000) / 100, t % 100)

def format_time_short(t):
    # 123:45
    if t == INVALID_TIME:
        return '--:--'
    t += 50
    return '%02d:%02d' % (t / 6000, (t % 6000) / 100)

def format_diff_time(t):
    s = format_time(t)
    if t >= 0:
        s = '+' + s
    return s
    
class TimeZone(tzinfo):
    def __init__(self, offset, dst_offset, name):
        self.offset = offset
        self.dst_offset = dst_offset
        self.name = name
    def utcoffset(self, dt):
        return timedelta(hours = self.offset) + self.dst(dt)
    def dst(self, dt):
        return timedelta(hours = self.dst_offset)
    def tzname(self, dt):
        return self.name
    def __str__(self):
        return self.tzname(None)

#CET = TimeZone(1, 0, 'CET')
CEST = TimeZone(1, 1, 'CEST')

ACTIVE_TIMEZONE = CEST

def now():
    return datetime.now(ACTIVE_TIMEZONE)

def today():
    return now().date()

def now_str():
    return now().ctime() + ' ' + str(ACTIVE_TIMEZONE)

def occurred(date, offset_days):
    return date <= today() + timedelta(days = offset_days) 
