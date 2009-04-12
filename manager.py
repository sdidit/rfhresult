#!/usr/bin/env python

import wsgiref.handlers
from google.appengine.ext import webapp
from models import is_current_user_result_manager
import settings
import manager_views
        
def main():
    application = webapp.WSGIApplication([
        ('/manager/rally/(.*)/', manager_views.RallyHandler),
        ('/manager/', manager_views.ManagerHandler),
        ] if is_current_user_result_manager() else [], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
