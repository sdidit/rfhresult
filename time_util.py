
INVALID_TIME = -99999999

def format_time(t):
    if t == INVALID_TIME:
        return u'--:--.--'
    return u'%02d:%02d.%02d' % (t / 6000, (t % 6000) / 100, t % 100)
