#!/usr/bin/env python

from wsgiref.handlers import CGIHandler
from google.appengine.ext import webapp
from settings import DEBUG
import views

def main():
    application = webapp.WSGIApplication([
        ('/', views.MainHandler),
        ('/rally/(.*)/results/csv/(.*)', views.CSVRallyResultsHandler),
        ('/rally/(.*)/results/top/', views.RallyTopResultsHandler),
        ('/rally/(.*)/results/', views.RallyResultsHandler),
        ('/rally/(.*)/prov_results/', views.RallyLiveResultsHandler),
        ('/rally/(.*)/image/', views.RallyImageHandler),
        ('/rally/results/top/', views.RallyTopResultsHandler),
        ('/rally/(.*)/', views.RallyHandler),
        ('/champ/(.*)/raw/rally/(.*)/results/', views.RawRallyResultsHandler), #redirects
        ('/champ/(.*)/rally/(.*)/results/raw/', views.RawRallyResultsHandler), #redirects
        ('/champ/(.*)/rally/(.*)/results/', views.OldRallyResultsHandler), #redirects
        ('/champ/(.*)/drivers/', views.ChampDriversHandler),
        ('/champ/(.*)/results/', views.ChampResultsHandler),
        ('/champ/(.*)/raw/', views.RawChampStandingsHandler), #redirects
        ('/champ/(.*)/xml/(.*)', views.XMLChampStandingsHandler),
        ('/champ/(.*)/top/', views.ChampTopStandingsHandler),
        ('/champ/(.*)/', views.ChampStandingsHandler),
        ('/champ/', views.ChampListHandler),
        ('/member/(.*)/', views.MemberHandler),
        ('/member/', views.MemberListHandler),
        ('/rank/stage/(.*)/', views.StageRankHandler),
        ('/login/', views.LoginHandler), #unused
        ('/logout/', views.LogoutHandler), #unused
        ('/.*', views.PageNotFoundHandler),
        ], debug = DEBUG)
    CGIHandler().run(application)

if __name__ == '__main__':
    main()
