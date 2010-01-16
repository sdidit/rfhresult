import itertools

def first(predicate, seq):
    '''Get first element from seq that meets predicate, or None if no element meets the predicate'''
    for e in itertools.ifilter(predicate, seq):
        return e
    return None

