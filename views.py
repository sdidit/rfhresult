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
                'objects': models.Member.all().filter('country in ', ['nl', 'be']).order('name'),
            })))

class ChampListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.template_path('champ_list.html'), create_props({
                'title': 'Championships',
                'objects': models.Champ.all().filter('hidden', False).order('name'),
            })))

class ChampStandingsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        cls = self.request.get('class')
        if cls and not cls in champ.car_classes:
            cls = None
        flt = self.request.get('filter')
        try:
            flt = int(flt) if flt else 0
        except ValueError:
            flt = 0
        self.response.out.write(template.render(
            settings.template_path('champ_standings.html'), create_props({
                'title': unicode(champ),
                'champ': champ,
                'class': cls,
                'filter': flt,
                'filters': models.ALL_FILTERS,
                'rallies': champ.rally_set.order('start_date'),
                'standings': rally_util.cached_displayable_standings(champ, cls, flt == 0),
            })))

class RawChampStandingsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        cls = self.request.get('class')
        if cls and not cls in champ.car_classes:
            cls = None
        if cls is None:
            cls = ''
        self.redirect('/champ/%s/?class=%s?filter=0' % (obj_id, cls))

class ChampDriversHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        cls = self.request.get('class')
        if cls and not cls in champ.car_classes:
            cls = None
        flt = self.request.get('filter')
        try:
            flt = int(flt) if flt else 0
        except ValueError:
            flt = 0
        self.response.out.write(template.render(
            settings.template_path('champ_drivers.html'), create_props({
                'title': unicode(champ),
                'champ': champ,
                'class': cls,
                'filter': flt,
                'filters': models.ALL_FILTERS,
                'rallies': champ.rally_set.order('start_date'),
                'drivers': champ.participants(cls).order('plugin_id'),
            })))

class ChampResultsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        cls = self.request.get('class')
        if cls and not cls in champ.car_classes:
            cls = None
        flt = self.request.get('filter')
        try:
            flt = int(flt) if flt else 0
        except ValueError:
            flt = 0
        self.response.out.write(template.render(
            settings.template_path('champ_results.html'), create_props({
                'title': unicode(champ),
                'champ': champ,
                'class': cls,
                'filter': flt,
                'filters': models.ALL_FILTERS,
                'rallies': champ.rally_set.order('start_date'),
            })))


class RallyResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id):
        champ = models.Champ.get(champ_id)
        rally = models.Rally.get(rally_id)
        cls = self.request.get('class')
        if cls and not cls in champ.car_classes:
            cls = None
        stage = self.request.get('stage')
        flt = self.request.get('filter')
        try:
            flt = int(flt) if flt else 0
        except ValueError:
            flt = 0
        try:
            ss = int(stage) if stage else 0
        except ValueError:
            ss = 0
        if ss < 0 or ss > rally.stage_count:
            ss = 0
        
        # get results from plugin site
        results = rally_util.cached_displayable_results(champ, rally, cls, ss, flt == 0)

        self.response.out.write(template.render(
            settings.template_path('rally_results.html'), create_props({
                'title': unicode(champ),
                'champ': champ,
                'rally': rally,
                'class': cls,
                'filter': flt,
                'filters': models.ALL_FILTERS,
                'stage': ss,
                'stage_obj': rally.get_stage(ss),
                'stages': range(1, rally.stage_count + 1),
                'results': results,
            })))

class RawRallyResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id):
        champ = models.Champ.get(champ_id)
        rally = models.Rally.get(rally_id)
        cls = self.request.get('class')
        if cls and not cls in champ.car_classes:
            cls = None
        if cls is None:
            cls = ''
        flt = self.request.get('filter')
        if flt is None:
            flt = ''
        stage = self.request.get('stage')
        if stage is None:
            stage = ''
        self.redirect('/champ/%s/rally/%s/results/?class=%s&filter=0&stage=%s' % (champ_id, rally_id , cls, stage))

class CSVRallyResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id, name):
        champ = models.Champ.get(champ_id)
        rally = models.Rally.get(rally_id)
        cls = self.request.get('class')
        if cls and not cls in champ.car_classes:
            cls = None
        flt = self.request.get('filter')
        try:
            flt = int(flt) if flt else 0
        except ValueError:
            flt = 0
        stage = self.request.get('stage')
        try:
            ss = int(stage) if stage else 0
        except ValueError:
            ss = 0
        if ss < 0 or ss > rally.stage_count:
            ss = 0
        
        self.response.headers['Content-Type'] = 'text/csv'

        results = rally_util.csv_results(champ, rally, cls, flt == 0)
        for result in results:
            self.response.out.write(', '.join(result) + '\r\n')
