#!/usr/bin/env python

import wsgiref.handlers
from google.appengine.ext import webapp
import settings
import views
        
def main():
    application = webapp.WSGIApplication([
        ('/', views.MainHandler),
        ('/champ/(.*)/rally/(.*)/results/', views.RallyResultsHandler),
        ('/champ/(.*)/rally/(.*)/results/raw/', views.RawRallyResultsHandler),
        ('/champ/(.*)/rally/(.*)/results/csv/(.*)', views.CSVRallyResultsHandler),
        ('/champ/(.*)/drivers/', views.ChampDriversHandler),
        ('/champ/(.*)/results/', views.ChampResultsHandler),
        ('/champ/(.*)/', views.ChampStandingsHandler),
        ('/champ/', views.ChampListHandler),
        ('/members/', views.MemberListHandler),
        ('/login/', views.LoginHandler),
        ('/logout/', views.LogoutHandler),
        ], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
