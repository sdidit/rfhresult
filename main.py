#!/usr/bin/env python

import os
os.environ['DJANGO_SETTINGS_MODULE'] = 'settings'

from google.appengine.dist import use_library
use_library('django', '1.2')

from wsgiref.handlers import CGIHandler
from google.appengine.ext import webapp
from settings import DEBUG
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
        ('/champ/(.*)/results/xml/', views.XMLChampResultsHandler),
        ('/champ/(.*)/raw/', views.RawChampStandingsHandler), #redirects
        ('/champ/(.*)/xml/(.*)', views.XMLChampStandingsHandler),
        ('/champ/(.*)/', views.ChampStandingsHandler),
        ('/champ/', views.ChampListHandler),
        ('/teamcup/standings/', views.TeamCupStandingsHandler),
        ('/member/(.*)/', views.MemberHandler),
        ('/member/', views.MemberListHandler),
        ('/team/', views.TeamListHandler),
        ('/team/(.*)/image/', views.TeamBannerHandler),
        ('/rank/stage/(.*)/', views.StageRankHandler),
        ('/mijnrally/upcoming/', views.UpcomingRalliesHandler),
        ('/mijnrally/rally/results/top/', views.RallyTopResultsHandler),
        ('/mijnrally/rally/(.*)/results/top/', views.RallyTopResultsHandler),
        ('/mijnrally/champ/(.*)/top/', views.ChampTopStandingsHandler),
        ('/mijnrally/teamcup/top/', views.TeamCupTopStandingsHandler),
        ('/login/', views.LoginHandler), #unused
        ('/logout/', views.LogoutHandler), #unused
        ('/.*', views.PageNotFoundHandler),
        ], debug = DEBUG)
    CGIHandler().run(application)

if __name__ == '__main__':
    main()
