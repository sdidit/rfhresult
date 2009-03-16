import logging
from google.appengine.ext import webapp
from google.appengine.api import memcache
from google.appengine.api import users
from google.appengine.ext.webapp import template
from google.appengine.ext.db import djangoforms
from views import create_props
import settings
import models
import admin_forms
import rally_util


def notify_result_manager_added(user):
    from google.appengine.api import mail
    mail.send_mail(sender='sdidit@gmail.com',
              to="RFHResult Admin <sdidit@gmail.com>",
              subject="[RFHResult] A result manager has been added",
              body="%s with email address %s has been added as a result manager.\n"
              % (user, user.email()))

def notify_result_manager_deleted(user):
    from google.appengine.api import mail
    mail.send_mail(sender='sdidit@gmail.com',
              to="RFHResult Admin <sdidit@gmail.com>",
              subject="[RFHResult] A result manager has been deleted",
              body="%s with email address %s has been deleted as a result manager.\n"
              % (user, user.email()))


    
# base form for admin forms
class AdminFormHandler(webapp.RequestHandler):
    def render_form(self, form, tmpl, title):
        self.response.out.write(template.render(
            settings.admin_template_path(tmpl), create_props({
                'title': title,
                'form': form,
            })))

class AdminHandler(webapp.RequestHandler):
    def get(self):
        stats = memcache.get_stats()
        hits = stats['hits']
        misses = stats['misses']
        total = hits + misses
        if total:
            hit_ratio = (hits * 100) / total
        else:
            hit_ratio = 0
        stats['hit_ratio'] = hit_ratio
        stats['oldest_item_age'] = int(stats['oldest_item_age'] / 60)
        props = create_props({
                'title': 'Admin Console',
            })
        props.update(stats)
        self.response.out.write(template.render(
            settings.admin_template_path('admin.html'), props))


class FlushCacheHandler(webapp.RequestHandler):
    def get(self):
        memcache.flush_all()
        message = 'Cache has been flushed'
        self.redirect('/admin/')
        
class ResultManagerListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.admin_template_path('manager_list.html'), create_props({
                'title': 'Admin Console - Result Manager List',
                'objects': models.ResultManager.all().order('user'),
            })))

class AddResultManagerHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddResultManagerHandler, self).render_form(form, 'manager_add.html', 'Add Result Manager')
    def get(self):
        self.render_form(admin_forms.ResultManagerForm())
    def post(self):
        form = admin_forms.ResultManagerForm(self.request.POST)
        if form.is_valid():
            obj = form.save(commit = False)
            old_obj = obj.find()
            if not old_obj:
                obj.put()
                notify_result_manager_added(obj.user)
                self.redirect('/admin/manager/')
            else:
                form.errors['__all__'] = 'Error adding result manager: A result manager with this account already exists'
                self.render_form(form)
        else:
            self.render_form(form)
        
class DeleteResultManagerHandler(webapp.RequestHandler):
    def post(self, obj_id):
        obj = models.ResultManager.get(obj_id)
        if obj:
            obj.delete()
            notify_result_manager_deleted(obj.user)
        self.redirect('/admin/manager/')


class MemberListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.admin_template_path('member_list.html'), create_props({
                'title': 'Admin Console - Member List',
                'objects': models.Member.all().order('name'),
            })))

class AddMemberHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddMemberHandler, self).render_form(form, 'member_add.html', 'Add Member')
    def get(self):
        self.render_form(admin_forms.MemberForm())
    def post(self):
        form = admin_forms.MemberForm(self.request.POST)
        if form.is_valid():
            obj = form.save(commit = False)
            old_obj = obj.find()
            if not old_obj:
                obj.put()
                self.redirect('/admin/member/')
            else:
                form.errors['__all__'] = 'Error adding member: A member with this name already exists'
                self.render_form(form)
        else:
            self.render_form(form)
        
class EditMemberHandler(AdminFormHandler):
    def render_form(self, form):
        super(EditMemberHandler, self).render_form(form, 'member_edit.html', 'Edit Member')
    def get(self, obj_id):
        obj = models.Member.get(obj_id)
        self.render_form(admin_forms.MemberForm(instance = obj))
    def post(self, obj_id):
        obj = models.Member.get(obj_id)
        form = admin_forms.MemberForm(self.request.POST, instance = obj)
        if form.is_valid():
            obj = form.save(commit = False)
            old_obj = obj.find()
            if not old_obj or obj.key() == old_obj.key():
                obj.put()
                #rally_util.clear_cache()
                self.redirect('/admin/member/')
            else:
                form.errors['__all__'] = 'Error editing member: A member with this name already exists'
                self.render_form(form)
        else:
            self.render_form(form)
        
class DeleteMemberHandler(webapp.RequestHandler):
    def get(self, obj_id):
        obj = models.Member.get(obj_id)
        self.response.out.write(template.render(
            settings.admin_template_path('member_delete.html'), create_props({
                'title': 'Admin Console - Delete Member',
                'object': obj,
            })))
    def post(self, obj_id):
        obj = models.Member.get(obj_id)
        if obj:
            obj.delete()
            #rally_util.clear_cache()
        self.redirect('/admin/member/')

        
class ChampListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.admin_template_path('champ_list.html'), create_props({
                'title': 'Admin Console - Championship List',
                'objects': models.Champ.all().order('name'),
            })))

class AddChampHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddChampHandler, self).render_form(form, 'champ_add.html', 'Add Championship')
    def get(self):
        self.render_form(admin_forms.ChampForm())
    def post(self):
        form = admin_forms.ChampForm(self.request.POST)
        if form.is_valid():
            obj = form.save(commit = False)
            old_obj = obj.find()
            if not old_obj:
                obj.put()
                self.redirect('/admin/champ/')
            else:
                form.errors['__all__'] = 'Error adding championship: A championship with this name already exists'
                self.render_form(form)
        else:
            self.render_form(form)
        
class EditChampHandler(webapp.RequestHandler):
    def render_form(self, form):
        self.response.out.write(template.render(
            settings.admin_template_path('champ_edit.html'), create_props({
                'title': 'Edit Championship',
                'form': form,
                'rallies': form.instance.rally_set.order('start_date'),
                'drivers': form.instance.driver_set.order('plugin_id'),
            })))
    def get(self, obj_id):
        obj = models.Champ.get(obj_id)
        self.render_form(admin_forms.ChampForm(instance = obj))
    def post(self, obj_id):
        obj = models.Champ.get(obj_id)
        form = admin_forms.ChampForm(self.request.POST, instance = obj)
        if form.is_valid():
            obj = form.save(commit = False)
            old_obj = obj.find()
            if not old_obj:
                obj.put()
                self.redirect('/admin/champ/')
            else:
                form.errors['__all__'] = 'Error editing championship: A championship with this name already exists'
                self.render_form(form)
        else:
            self.render_form(form)

class DeleteChampHandler(webapp.RequestHandler):
    def get(self, obj_id):
        obj = models.Champ.get(obj_id)
        self.response.out.write(template.render(
            settings.admin_template_path('champ_delete.html'), create_props({
                'title': 'Admin Console - Delete Championship',
                'object': obj,
            })))
    def post(self, obj_id):
        obj = models.Champ.get(obj_id)
        if obj:
            obj.delete()
        self.redirect('/admin/champ/')

        
class AddRallyHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddRallyHandler, self).render_form(form, 'rally_add.html', 'Add Rally')
    def get(self, champ_id):
        rally = models.Rally(name = 'New rally', champ = models.Champ.get(champ_id))
        self.render_form(admin_forms.RallyForm(instance = rally))
    def post(self, champ_id):
        form = admin_forms.RallyForm(self.request.POST)
        form.champ = champ_id
        if form.is_valid():
            obj = form.save(commit = False)
            obj.champ = models.Champ.get(champ_id)
            obj.put()
            self.redirect('/admin/champ/' + champ_id + '/')
        else:
            self.render_form(form)
        
class EditRallyHandler(AdminFormHandler):
    def render_form(self, form):
        super(EditRallyHandler, self).render_form(form, 'rally_edit.html', 'Edit Rally')
    def get(self, champ_id, obj_id):
        rally = models.Rally.get(obj_id)
        self.render_form(admin_forms.RallyForm(instance = rally))
    def post(self, champ_id, obj_id):
        obj = models.Rally.get(obj_id)
        form = admin_forms.RallyForm(self.request.POST, instance = obj)
        if form.is_valid():
            obj = form.save(commit = False)
            obj.champ = models.Champ.get(champ_id)
            obj.put()
            #rally_util.clear_cache()
            self.redirect('/admin/champ/' + champ_id + '/')
        else:
            self.render_form(form)
        
class DeleteRallyHandler(AdminFormHandler):
    def get(self, champ_id, obj_id):
        obj = models.Rally.get(obj_id)
        self.response.out.write(template.render(
            settings.admin_template_path('rally_delete.html'), create_props({
                'title': 'Admin Console - Delete Rally',
                'object': obj,
            })))
    def post(self, champ_id, obj_id):
        obj = models.Rally.get(obj_id)
        if obj:
            obj.delete()
        self.redirect('/admin/champ/' + champ_id + '/')

        
class AddDriverHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddDriverHandler, self).render_form(form, 'driver_add.html', 'Add Driver')
    def get(self, champ_id):
        driver = models.Driver(champ = models.Champ.get(champ_id))
        self.render_form(admin_forms.DriverForm(instance = driver))
    def post(self, champ_id):
        form = admin_forms.DriverForm(self.request.POST)
        form.champ = champ_id
        if form.is_valid():
            obj = form.save(commit = False)
            obj.champ = models.Champ.get(champ_id)
            obj.put()
            #rally_util.clear_cache()
            self.redirect('/admin/champ/' + champ_id + '/')
        else:
            self.render_form(form)
        
class EditDriverHandler(AdminFormHandler):
    def render_form(self, form):
        super(EditDriverHandler, self).render_form(form, 'driver_edit.html', 'Edit Driver')
    def get(self, champ_id, obj_id):
        driver = models.Driver.get(obj_id)
        self.render_form(admin_forms.DriverForm(instance = driver))
    def post(self, champ_id, obj_id):
        obj = models.Driver.get(obj_id)
        form = admin_forms.DriverForm(self.request.POST, instance = obj)
        if form.is_valid():
            obj = form.save(commit = False)
            obj.champ = models.Champ.get(champ_id)
            obj.put()
            #rally_util.clear_cache()
            self.redirect('/admin/champ/' + champ_id + '/')
        else:
            self.render_form(form)
        
class DeleteDriverHandler(AdminFormHandler):
    def get(self, champ_id, obj_id):
        obj = models.Driver.get(obj_id)
        self.response.out.write(template.render(
            settings.admin_template_path('driver_delete.html'), create_props({
                'title': 'Admin Console - Delete Driver',
                'object': obj,
            })))
    def post(self, champ_id, obj_id):
        obj = models.Driver.get(obj_id)
        if obj:
            obj.delete()
            #rally_util.clear_cache()
        self.redirect('/admin/champ/' + champ_id + '/')
