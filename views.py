from google.appengine.ext import webapp
from google.appengine.ext.webapp import template
from google.appengine.api import users
from google.appengine.api import mail
from django.core.paginator import ObjectPaginator, InvalidPage
import settings
import models
import forms
import rally_util

def create_props(props):
    p = models.base_user_props().copy()
    p.update(props)
    return p


class LogoutHandler(webapp.RequestHandler):
    def get(self):
        self.redirect(users.create_logout_url('/'))

class LoginHandler(webapp.RequestHandler):
    def get(self):
        self.redirect(users.create_login_url('/'))


class MainHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.template_path('main.html'), create_props({
                'title': 'Rallying For Holland Results',
            })))

class MemberListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.template_path('members.html'), create_props({
                'title': 'Members',
                'objects': models.Member.all().order('name'),
            })))

class ChampListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.template_path('champ_list.html'), create_props({
                'title': 'Championships',
                'objects': models.Champ.all().order('name'),
            })))

class ChampHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        self.response.out.write(template.render(
            settings.template_path('champ.html'), create_props({
                'title': unicode(champ),
                'object': champ,
            })))

class ChampDriversHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        self.response.out.write(template.render(
            settings.template_path('champ_drivers.html'), create_props({
                'title': 'Participants of ' + unicode(champ),
                'champ': champ,
                'drivers': champ.participants().order('plugin_id'),
            })))

class ChampResultsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        standings =  rally_util.cached_displayable_standings(champ)
        self.response.out.write(template.render(
            settings.template_path('champ_results.html'), create_props({
                'title': unicode(champ),
                'champ': champ,
                'rallies': champ.rally_set.order('start_date'),
                'standings': standings,
            })))

class RallyResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id):
        champ = models.Champ.get(champ_id)
        rally = models.Rally.get(rally_id)
        ss = 0
        
        # get results from plugin site
        results = rally_util.cached_displayable_results(champ, rally, ss)

        self.response.out.write(template.render(
            settings.template_path('rally_results.html'), create_props({
                'title': 'Results for ' + rally.name,
                'champ': champ,
                'rally': rally,
                'ss': ss,
                'stages': range(1, rally.stage_count + 1),
                'results': results,
            })))

class RallyStageResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id, stage):
        champ = models.Champ.get(champ_id)
        rally = models.Rally.get(rally_id)
        ss = int(stage)
        if ss < 1 or ss > rally.stage_count:
            ss = 1

        # get results from plugin site
        results = rally_util.cached_displayable_results(champ, rally, ss)

        self.response.out.write(template.render(
            settings.template_path('rally_results.html'), create_props({
                'title': 'Results for ' + rally.name,
                'champ': champ,
                'rally': rally,
                'ss': ss,
                'stage_name': rally.stage_names[ss - 1],
                'stages': range(1, rally.stage_count + 1),
                'results': results,
            })))
