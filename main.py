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
        ('/champs/', views.ChampListHandler),
        ('/results/(\d\d?)/', views.StageResultsHandler),
        ('/results/', views.ResultsHandler),
        ], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
