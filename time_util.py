
def format_time(t):
    return u'%02d:%02d.%02d' % (t / 6000, (t % 6000) / 100, t % 100)
