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

class ChampHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        self.response.out.write(template.render(
            settings.template_path('champ.html'), create_props({
                'title': unicode(champ),
                'object': champ,
            })))

class ChampListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.template_path('champ_list.html'), create_props({
                'title': 'Championships',
                'objects': models.Champ.all().order('name'),
            })))

class ChampDriversHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        self.response.out.write(template.render(
            settings.template_path('champ_drivers.html'), create_props({
                'title': 'Participants of ' + unicode(champ),
                'champ': champ,
                'drivers': champ.driver_set.order('plugin_id'),
            })))

class ChampResultsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        self.response.out.write(template.render(
            settings.template_path('champ_results.html'), create_props({
                'title': 'Results for ' + unicode(champ),
                'champ': champ,
                'rallies': champ.rally_set.order('start_date'),
            })))

class RallyResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id):
        champ = models.Champ.get(champ_id)
        rally = models.Rally.get(rally_id)
        
        self.response.out.write(template.render(
            settings.template_path('rally_results.html'), create_props({
                'title': 'Results for ' + rally.name,
                'champ': champ,
                'rally': rally,
                'stages': range(1, rally.stage_count + 1),
                'results': [],
            })))

class RallyStageResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id, stage):
        champ = models.Champ.get(champ_id)
        rally = models.Rally.get(rally_id)
        ss = int(stage)

        # hardcoded for testing
        #rally.name = 'Rali da Camacha'

        # get results from rsrbr site
        results = rally_util.stage_results(champ, rally, ss)

        # filter on our own registered drivers
        plugin_ids = set(map(lambda d: d.plugin_id, champ.driver_set))
        filtered_results = filter(lambda r: r[0] in plugin_ids, results)

        # convert to template parameters
        def full_result(r):
            plugin_id, split1, split2, time = r
            driver = champ.driver_set.filter('plugin_id = ', plugin_id).get()
            return (driver.member.country, driver.member.name, plugin_id, driver.car_class, driver.car, split1, split2, time)
        results = map(full_result, filtered_results)
        
        self.response.out.write(template.render(
            settings.template_path('stage_results.html'), create_props({
                'title': 'Results for ' + rally.name + ' SS' + str(ss),
                'champ': champ,
                'rally': rally,
                'stages': range(1, rally.stage_count + 1),
                'results': results,
            })))
