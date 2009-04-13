#!/usr/bin/env python

import wsgiref.handlers
from google.appengine.ext import webapp
import settings
import views
        
def main():
    application = webapp.WSGIApplication([
        ('/', views.MainHandler),
        ('/champ/(.*)/raw/rally/(.*)/results/', views.RawRallyResultsHandler), #redirects
        ('/champ/(.*)/rally/(.*)/results/raw/', views.RawRallyResultsHandler), #redirects
        ('/champ/(.*)/rally/(.*)/results/csv/(.*)', views.CSVRallyResultsHandler),
        ('/champ/(.*)/rally/(.*)/results/', views.RallyResultsHandler),
        ('/champ/(.*)/drivers/', views.ChampDriversHandler),
        ('/champ/(.*)/results/', views.ChampResultsHandler),
        ('/champ/(.*)/raw/', views.RawChampStandingsHandler), #redirects
        ('/champ/(.*)/', views.ChampStandingsHandler),
        ('/champ/', views.ChampListHandler),
        ('/members/', views.MemberListHandler),
        ('/login/', views.LoginHandler),
        ('/logout/', views.LogoutHandler),
        ], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
