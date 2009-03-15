from google.appengine.ext import webapp
from google.appengine.ext.webapp import template
from google.appengine.api import users
from google.appengine.api import mail
from django.core.paginator import ObjectPaginator, InvalidPage
import settings
import models
import forms
import rsrbr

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
        user = users.get_current_user()
        self.response.out.write(template.render(
            settings.template_path('members.html'), create_props({
                'title': 'Members',
                'objects': models.Member.all().order('name'),
            })))

class ChampListHandler(webapp.RequestHandler):
    def get(self):
        user = users.get_current_user()
        self.response.out.write(template.render(
            settings.template_path('champs.html'), create_props({
                'title': 'Championships',
                'objects': models.Champ.all().order('name'),
            })))

        
        
class ResultsHandler(webapp.RequestHandler):
    def get(self):
        champ = models.Champ.all().filter('name = ', 'Mijndomein Rallysprint Championship 2009').get()
        rallies = models.Rally.all().filter('champ = ', champ)
        rally = rallies[0]

        rallyname = rally.name
        rallyname = 'Rali da Camacha'

        self.response.out.write(template.render(
            settings.template_path('rally_result_preview.html'), create_props({
                'title': 'Results for ' + rallyname,
                'stages': range(1, rally.stage_count + 1),
                'results': [],
            })))

class StageResultsHandler(webapp.RequestHandler):
    def get(self, stage):
        ss = int(stage)
        champ = models.Champ.all().filter('name = ', 'Mijndomein Rallysprint Championship 2009').get()
        rallies = models.Rally.all().filter('champ = ', champ)
        rally = rallies[0]
        drivers = models.Driver.all().filter('champ = ', champ)
        plugin_ids = set(map(lambda d: d.plugin_id, drivers))

        rallyname = rally.name
        rallyname = 'Rali da Camacha'
        #rallyname = 'Account Software Sprint'
        
        results = rsrbr.stage_results(rallyname, ss)
        filtered_results = filter(lambda r: r[0] in plugin_ids, results)
        def full_result(r):
            plugin_id, split1, split2, time = r
            driver = models.Driver.all().filter('plugin_id = ', plugin_id).filter('champ = ', champ).get()
            return (driver.member.country, driver.member.name, plugin_id, driver.car_class, driver.car, split1, split2, time)
        results = map(full_result, filtered_results)
        self.response.out.write(template.render(
            settings.template_path('stage_result_preview.html'), create_props({
                'title': 'Results for ' + rallyname + ' SS' + str(ss),
                'stages': range(1, rally.stage_count + 1),
                'results': results,
            })))
