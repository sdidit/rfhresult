#!/usr/bin/env python

import wsgiref.handlers
from google.appengine.ext import webapp
import settings
import manager_views
        
def main():
    application = webapp.WSGIApplication([
        ('/manager/rally/(.*)/', manager_views.RallyHandler),
        ('/manager/', manager_views.ManagerHandler),
        ], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
