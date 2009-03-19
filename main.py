#!/usr/bin/env python

import wsgiref.handlers
from google.appengine.ext import webapp
import settings
import views
        
def main():
    application = webapp.WSGIApplication([
        ('/', views.MainHandler),
        ('/login/', views.LoginHandler),
        ('/logout/', views.LogoutHandler),
        ('/members/', views.MemberListHandler),
        ('/champ/(.*)/rally/(.*)/results/', views.RallyResultsHandler),
        ('/champ/(.*)/rally/(.*)/results/(\d\d?)/', views.RallyStageResultsHandler),
        #('/champ/(.*)/drivers/', views.ChampDriversHandler),
        #('/champ/(.*)/results/', views.ChampResultsHandler),
        ('/champ/(.*)/', views.ChampHandler),
        ('/champ/', views.ChampListHandler),
        ], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
