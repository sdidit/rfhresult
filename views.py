from google.appengine.ext import webapp
from google.appengine.ext.webapp import template
from google.appengine.api import users
from google.appengine.api import mail
from django.core.paginator import ObjectPaginator, InvalidPage
import settings
import models
import forms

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

