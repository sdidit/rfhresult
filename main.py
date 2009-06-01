#!/usr/bin/env python

import wsgiref.handlers
from google.appengine.ext import webapp
import settings
import views

def main():
    application = webapp.WSGIApplication([
        ('/', views.MainHandler),
        ('/rally/(.*)/results/csv/(.*)', views.CSVRallyResultsHandler),
        ('/rally/(.*)/results/', views.RallyResultsHandler),
        ('/rally/(.*)/prov_results/', views.RallyLiveResultsHandler),
        ('/rally/(.*)/image/', views.RallyImageHandler),
        ('/rally/(.*)/', views.RallyHandler),
        ('/champ/(.*)/raw/rally/(.*)/results/', views.RawRallyResultsHandler), #redirects
        ('/champ/(.*)/rally/(.*)/results/raw/', views.RawRallyResultsHandler), #redirects
        ('/champ/(.*)/rally/(.*)/results/', views.OldRallyResultsHandler), #redirects
        ('/champ/(.*)/drivers/', views.ChampDriversHandler),
        ('/champ/(.*)/results/', views.ChampResultsHandler),
        ('/champ/(.*)/raw/', views.RawChampStandingsHandler), #redirects
        ('/champ/(.*)/xml/(.*)', views.XMLChampStandingsHandler),
        ('/champ/(.*)/', views.ChampStandingsHandler),
        ('/champ/', views.ChampListHandler),
        ('/member/(.*)/', views.MemberHandler),
        ('/member/', views.MemberListHandler),
        ('/login/', views.LoginHandler),
        ('/logout/', views.LogoutHandler),
        ('/.*', views.PageNotFoundHandler),
        ], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
