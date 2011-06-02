
sub_colors = ('3042fb', '76a4fb')
legenda_colors = ('ff0000', '00ff00', '0000ff', 'ffff00', '00ffff', 'ff00ff')
                  
class ChartItem(object):
    def __init__(self, name, values):
        self.name = name.encode('utf-8', 'ignore')
        self.values = values

def _build_chart_url(params):
    return 'https://chart.googleapis.com/chart?' + '&'.join('='.join(param) for param in params)

def create_bar_chart(items, width = 600, tick_round = -2):
    #https://chart.googleapis.com/chart?chxt=x,y&cht=bvs&chd=s:cEj9U&chco=76A4FB&chls=2.0&chs=200x125&chxl=0:|Jan|Feb|Mar|Apr|May
    params = []
    params.append(('chxt', 'x,y'))
    params.append(('cht', 'bhs')) # bar, horizontal, stacked 
    params.append(('chf', 'bg,s,ffeebb')) #solid background fill
    params.append(('chm', 'N,000000,-1,-1,11')) #data label
    sub_count = len(items[0].values) if items else 0
    if sub_count:
        data = '|'.join((','.join(str(item.values[i]) for item in items)) for i in range(sub_count))
        params.append(('chd', 't:' + data))
        end_val = str(round(sum(items[0].values) + (10 ** (-tick_round)), tick_round))
        params.append(('chxr', '0,0,' + end_val)) #range
        params.append(('chds', '0,' + end_val)) #scale
        params.append(('chxs', '1,N,503010')) # style
        params.append(('chco', ','.join(sub_colors[:sub_count])))
    params.append(('chls', '2.0'))
    params.append(('chs', str(width) + 'x' + str(30 + 27 * len(items)))) # size in pixels, bar is 24px, spacing is 3px
    names = '|'.join(item.name for item in reversed(items))
    params.append(('chxl', '1:|' + names)) # labels
    return _build_chart_url(params)

def create_line_chart(items, width = 800, height = 600):
    #https://chart.googleapis.com/chart?&cht=ls&chd=t:0,30,60,70,90,95,100|20,30,40,50,60,70,80|10,30,40,45,52&chco=ff0000,00ff00,0000ff&chs=250x150&chdl=NASDAQ|FTSE100|DOW
    params = []
    params.append(('chxt', 'x,y'))
    params.append(('cht', 'ls')) # line
    data = '|'.join([str(item.values) for item in items])
    params.append(('chd', 't:' + data))
    params.append(('chco', ','.join(legenda_colors[:len(items)]))) # legenda colors
    params.append(('chs', str(width) + 'x' + str(height))) # size in pixels
    names = '|'.join([item.name for item in items])
    params.append(('chdl', names)) # labels
    return _build_chart_url(params)
