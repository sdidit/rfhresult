
INVALID_TIME = -99999999

def format_date(d):
    return d.strftime("%d-%b-%Y")

def format_time(t):
    if t == INVALID_TIME:
        return '--:--.--'
    return '%02d:%02d.%02d' % (t / 6000, (t % 6000) / 100, t % 100)
