import logging
from google.appengine.ext import webapp
from google.appengine.ext.webapp import template
from google.appengine.api import users
from google.appengine.ext.db import djangoforms
from views import create_props
import settings
import models
import manager_forms


# base form for result manager forms
class ManagerFormHandler(webapp.RequestHandler):
    def render_form(self, form, tmpl, title):
        self.response.out.write(template.render(
            settings.manager_template_path(tmpl), create_props({
                'title': title,
                'form': form,
            })))

class ManagerHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.manager_template_path('manager.html'), create_props({
                'title': 'Enter Results',
                'objects': models.Champ.all().order('name'),
            })))
