import logging
from google.appengine.ext import webapp
from google.appengine.ext.webapp import template
from google.appengine.api import users
from google.appengine.ext.db import djangoforms
import settings
import models
import manager_forms

def create_props(request, more_props):
    p = models.base_props(request)
    p.update(more_props)
    return p


# base form for result manager forms
class ManagerFormHandler(webapp.RequestHandler):
    def render_form(self, form, tmpl, title):
        self.response.out.write(template.render(
            settings.manager_template_path(tmpl), create_props(self.request, {
                'title': title,
                'form': form,
            })))

class ManagerHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.manager_template_path('manager.html'), create_props(self.request, {
                'title': 'Enter Results',
                'objects': models.Rally.all().order('champ').order('name'),
            })))

class RallyHandler(webapp.RequestHandler):
    def get(self, obj_id):
        rally = models.Rally.get(obj_id)
        self.response.out.write(template.render(
            settings.manager_template_path('rally_enter.html'), create_props(self.request, {
                'title': 'Enter Rally Results',
                'object': rally,
                'stages': map(lambda x: 'SS%d' % x, range(1, rally.stage_count + 1)),
            })))
