#!/usr/bin/env python

import os
os.environ['DJANGO_SETTINGS_MODULE'] = 'settings'

from google.appengine.dist import use_library
use_library('django', '1.2')

import wsgiref.handlers
from google.appengine.ext import webapp
import settings
import admin_views

TEMPLATE_DIRS = ('templates', 'templates/admin')

def main():
    application = webapp.WSGIApplication([
        ('/admin/', admin_views.AdminHandler),
        ('/admin/_flushcache/', admin_views.FlushCacheHandler),
        ('/admin/checkraces/', admin_views.CheckRacesHandler),
##        ('/admin/manager/', admin_views.ResultManagerListHandler),
##        ('/admin/manager/add/', admin_views.AddResultManagerHandler),
##        ('/admin/manager/(.*)/delete/', admin_views.DeleteResultManagerHandler),
        ('/admin/member/', admin_views.MemberListHandler),
        ('/admin/member/add/', admin_views.AddMemberHandler),
        ('/admin/member/(.*)/delete/', admin_views.DeleteMemberHandler),
        ('/admin/member/(.*)/', admin_views.EditMemberHandler),
        ('/admin/team/', admin_views.TeamListHandler),
        ('/admin/team/add/', admin_views.AddTeamHandler),
        ('/admin/team/(.*)/image/import/', admin_views.TeamBannerImportHandler),
        ('/admin/team/(.*)/image/', admin_views.TeamBannerHandler),
        ('/admin/team/(.*)/member/(.*)/delete/', admin_views.DeleteTeamMemberHandler),
        ('/admin/team/(.*)/member/add/', admin_views.AddTeamMemberHandler),
        ('/admin/team/(.*)/member/(.*)/', admin_views.EditTeamMemberHandler),
        ('/admin/team/(.*)/', admin_views.EditTeamHandler),
        ('/admin/teamcup/add/', admin_views.AddTeamCupHandler),
        ('/admin/champ/', admin_views.ChampListHandler),
        ('/admin/champ/add/', admin_views.AddChampHandler),
        ('/admin/champ/(.*)/rally/(.*)/stage/(.*)/clear_results/', admin_views.ClearStageResultsHandler),
        ('/admin/champ/(.*)/rally/(.*)/stage/(.*)/import_results/', admin_views.ImportStageResultsHandler),
        ('/admin/champ/(.*)/rally/(.*)/stage/(.*)/', admin_views.EditStageHandler),
        ('/admin/champ/(.*)/rally/(.*)/delete/', admin_views.DeleteRallyHandler),
        ('/admin/champ/(.*)/rally/(.*)/_flushcache/', admin_views.FlushRallyResultsHandler),
        ('/admin/champ/(.*)/rally/(.*)/image/import/', admin_views.RallyImageImportHandler),
        ('/admin/champ/(.*)/rally/(.*)/image/', admin_views.RallyImageHandler),
        ('/admin/champ/(.*)/rally/(.*)/import/', admin_views.ReimportRallyHandler),
        ('/admin/champ/(.*)/rally/(.*)/reimport/', admin_views.ReimportStagesHandler),
        ('/admin/champ/(.*)/rally/(.*)/clear_results/', admin_views.ClearRallyResultsHandler),
        ('/admin/champ/(.*)/rally/(.*)/clear_overall_results/', admin_views.ClearRallyOverallResultsHandler),
        ('/admin/champ/(.*)/rally/(.*)/import_overall_results/', admin_views.ImportRallyOverallResultsHandler),
        ('/admin/champ/(.*)/rally/(.*)/import_official_overall_results/', admin_views.ImportOfficialRallyOverallResultsHandler),
        ('/admin/champ/(.*)/rally/(.*)/delete_driver/', admin_views.DeleteRallyDriverResultsHandler),
        ('/admin/champ/(.*)/rally/add/', admin_views.AddRallyHandler),
        ('/admin/champ/(.*)/rally/import/', admin_views.ImportRallyHandler),
        ('/admin/champ/(.*)/rally/import_file/', admin_views.ImportFileRallyHandler),
        ('/admin/champ/(.*)/rally/(.*)/', admin_views.EditRallyHandler),
        ('/admin/champ/(.*)/blacklist/(.*)/delete/', admin_views.DeleteBlacklistedDriverHandler),
        ('/admin/champ/(.*)/blacklist/add/', admin_views.AddBlacklistedDriverHandler),
        ('/admin/champ/(.*)/driver/(.*)/delete/', admin_views.DeleteDriverHandler),
        ('/admin/champ/(.*)/driver/add/', admin_views.AddDriverHandler),
        ('/admin/champ/(.*)/driver/generate/', admin_views.GenerateDriversHandler),
        ('/admin/champ/(.*)/driver/(.*)/', admin_views.EditDriverHandler),
        ('/admin/champ/(.*)/_flushcache/', admin_views.FlushChampResultsHandler),
        ('/admin/champ/(.*)/delete/', admin_views.DeleteChampHandler),
        ('/admin/champ/(.*)/', admin_views.EditChampHandler),
        ], debug = settings.DEBUG)
    wsgiref.handlers.CGIHandler().run(application)

if __name__ == '__main__':
    main()
