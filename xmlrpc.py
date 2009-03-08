#!/usr/bin/env python

from SimpleXMLRPCServer import SimpleXMLRPCDispatcher
import logging
import wsgiref.handlers
from google.appengine.ext import webapp
from google.appengine.ext import db
import settings
import models


class XMLRPCHandler(object):
    def ping(self):
        return 'pong'

    def add(self, handle, key_id, attrs = None):
        if isinstance(handle, int):
            handle = str(handle)
        type_id = models.TypeReg.type_id_from_handle(handle)
        if not type_id:
            raise Exception('Invalid handle: ' + handle)
        entry = models.Entry(type_id = type_id, key_id = key_id)
        old_entry = entry.find()
        if old_entry:
            entry = old_entry
        if attrs:
            entry.update_attrs(attrs)
        entry.put()
    
    def remove(self, handle, key_id):
        if isinstance(handle, int):
            handle = str(handle)
        type_id = models.TypeReg.type_id_from_handle(handle)
        if not type_id:
            raise Exception('Invalid handle: ' + handle)
        entry = models.Entry(type_id = type_id, key_id = key_id)
        entry = models.Entry.find(entry)
        if entry:
            entry.delete()

    def get_list(self, type_id, length = 1000, offset = 0):
        entries = models.Entry.find_with_type(type_id, offset, length)
        return map(lambda entry: entry.key_id, entries)
    
    def get_filtered_list(self, type_id, filters, length = 1000, offset = 0):
        entries = models.Entry.find_with_type_and_filters(type_id, filters, offset, length)
        return map(lambda entry: entry.key_id, entries)
    
    def get_attributed_list(self, type_id, length = 1000, offset = 0):
        def get_single(entry):
            return (entry.key_id, entry.attrs())
        entries = models.Entry.find_with_type(type_id, offset, length)
        return map(get_single, entries)
    
    def get_list_with_attributes(self, type_id, attrs, length = 1000, offset = 0):
        def get_attrs(entry):
            return [entry.key_id] + [entry.get_attr(attr) for attr in attrs]
        entries = models.Entry.find_with_type_and_attrs(type_id, attrs, offset, length)
        return map(get_attrs, entries)
        
    
dispatcher = SimpleXMLRPCDispatcher(True, None)
dispatcher.register_instance(XMLRPCHandler())

def dispatch(xml):
    #logging.info(xml)
    result = dispatcher._marshaled_dispatch(xml)
    #logging.info(result)
    return result


class RPCHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write('There is no spoon.')
        
    def post(self):
        self.response.out.write(dispatch(self.request.body))

        
def main():
    application = webapp.WSGIApplication([
        ('/RPC2', RPCHandler),
        ], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
