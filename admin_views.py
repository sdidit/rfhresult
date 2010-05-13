import logging
from google.appengine.ext import webapp
from google.appengine.api import memcache
from google.appengine.api import users
from google.appengine.ext.webapp import template
from google.appengine.ext.db import djangoforms
import settings
import models
import admin_forms
import rally_util
import time_util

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

def create_props(request, more_props):
    p = models.base_props(request)
    p.update(more_props)
    return p

def stat_props():
    stats = memcache.get_stats()
    if stats is None:
        stats = {}
    else:
        hits = stats['hits']
        misses = stats['misses']
        total = hits + misses
        if total:
            hit_ratio = (hits * 100) / total
        else:
            hit_ratio = 0
        stats['hit_ratio'] = hit_ratio
        se = int(stats['oldest_item_age'])
        mi = se / 60
        ho = mi / 60
        da = ho / 24
        stats['oldest_item_age_days'] = da
        stats['oldest_item_age_hours'] = ho % 24
        stats['oldest_item_age_minutes'] = mi % 60
    return stats


# base form for admin forms
class AdminFormHandler(webapp.RequestHandler):
    def render_form(self, form, tmpl, title):
        self.response.out.write(template.render(
            settings.admin_template_path(tmpl), create_props(self.request, {
                'title': title,
                'form': form,
            })))


class AdminHandler(webapp.RequestHandler):
    def get(self):
        props = create_props(self.request, {
                'title': 'Admin Console',
            })
        props.update(stat_props())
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
            settings.admin_template_path('manager_list.html'), create_props(self.request, {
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
            obj = form.save()
            notify_result_manager_added(obj.user)
            self.redirect('/admin/manager/')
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
            settings.admin_template_path('member_list.html'), create_props(self.request, {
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
            form.save()
            self.redirect('/admin/member/')
        else:
            self.render_form(form)

class EditMemberHandler(AdminFormHandler):
    def render_form(self, form):
        super(EditMemberHandler, self).render_form(form, 'member_edit.html', 'Edit Member')
    def get(self, member_id):
        self.render_form(admin_forms.MemberForm(instance = models.Member.get(member_id)))
    def post(self, member_id):
        form = admin_forms.MemberForm(self.request.POST, instance = models.Member.get(member_id))
        if form.is_valid():
            form.save()
            self.redirect('/admin/member/')
        else:
            self.render_form(form)

class DeleteMemberHandler(webapp.RequestHandler):
    def get(self, member_id):
        member = models.Member.get(member_id)
        self.response.out.write(template.render(
            settings.admin_template_path('member_delete.html'), create_props(self.request, {
                'title': 'Admin Console - Delete Member',
                'object': member,
            })))
    def post(self, member_id):
        member = models.Member.get(member_id)
        if member:
            member.delete()
        self.redirect('/admin/member/')


class ChampListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.admin_template_path('champ_list.html'), create_props(self.request, {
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
            champ = form.save()
            champ.generate_participants()
            self.redirect('/admin/champ/' + str(champ.key()) + '/')
        else:
            self.render_form(form)

class EditChampHandler(webapp.RequestHandler):
    def render_form(self, form):
        self.response.out.write(template.render(
            settings.admin_template_path('champ_edit.html'), create_props(self.request, {
                'title': 'Edit Championship',
                'form': form,
                'rallies': form.instance.rallies(),
                'drivers': form.instance.driver_set.order('plugin_id'),
            })))
    def get(self, champ_id):
        self.render_form(admin_forms.ChampForm(instance = models.Champ.get(champ_id)))
    def post(self, champ_id):
        form = admin_forms.ChampForm(self.request.POST, instance = models.Champ.get(champ_id))
        if form.is_valid():
            form.save()
            self.redirect('/admin/champ/')
        else:
            self.render_form(form)

class DeleteChampHandler(webapp.RequestHandler):
    def get(self, champ_id):
        champ = models.Champ.get(champ_id)
        self.response.out.write(template.render(
            settings.admin_template_path('champ_delete.html'), create_props(self.request, {
                'title': 'Admin Console - Delete Championship',
                'object': champ,
            })))
    def post(self, champ_id):
        champ = models.Champ.get(champ_id)
        if champ:
            champ.delete()
        self.redirect('/admin/champ/')



class ChampSubFormHandler(webapp.RequestHandler):
    def render_form(self, form, champ, tmpl, title):
        self.response.out.write(template.render(
            settings.admin_template_path(tmpl), create_props(self.request, {
                'title': title,
                'form': form,
                'champ': champ,
            })))

class AddRallyHandler(ChampSubFormHandler):
    def render_form(self, form, champ):
        super(AddRallyHandler, self).render_form(form, champ, 'rally_add.html', 'Add Rally')
    def get(self, champ_id):
        champ = models.Champ.get(champ_id)
        self.render_form(admin_forms.RallyForm(instance = models.Rally(champ = champ)), champ)
    def post(self, champ_id):
        champ = models.Champ.get(champ_id)
        form = admin_forms.RallyForm(self.request.POST, instance = models.Rally(champ = champ))
        if form.is_valid():
            rally = form.save(commit = False)
            rally.import_image()
            rally.put()
            rally.generate_stages()
            rally_util.flush_standings(champ)
            self.redirect('/admin/champ/' + champ_id + '/rally/' + str(rally.key()) + '/')
        else:
            self.render_form(form, champ)

class EditRallyHandler(webapp.RequestHandler):
    def render_form(self, form):
        self.response.out.write(template.render(
            settings.admin_template_path('rally_edit.html'), create_props(self.request, {
                'title': 'Edit Rally',
                'form': form,
                'champ': form.instance.champ,
                'stages': form.instance.stages(),
                'image_width': models.RALLY_IMAGE_WIDTH,
            })))
    def get(self, champ_id, rally_id):
        self.render_form(admin_forms.RallyForm(instance = models.Rally.get(rally_id)))
    def post(self, champ_id, rally_id):
        form = admin_forms.RallyForm(self.request.POST, instance = models.Rally.get(rally_id))
        if form.is_valid():
            rally = form.save(commit = False)
            rally.import_image()
            rally.put()
            rally.generate_stages()
            rally_util.flush_rally_results(rally)
            self.redirect('/admin/champ/' + champ_id + '/')
        else:
            self.render_form(form)

class RallyImageHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        if rally.image_data:
            self.response.headers['Content-Type'] = models.RALLY_IMAGE_CONTENT_TYPE
            self.response.out.write(rally.image_data)

class RallyImageImportHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        data = self.request.POST.get('image')
        if data is not None:
            if rally.import_image(data.file.read()):
                rally.image_link = None
                rally.put()
        else:
            # clear image
            rally.image_data = None
            rally.put()
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class ImportRallyHandler(webapp.RequestHandler):
    def render_form(self, champ, name = '', error = None):
        self.response.out.write(template.render(
            settings.admin_template_path('rally_import.html'), create_props(self.request, {
                'title': 'Import Rally',
                'champ': champ,
                'error': error,
                'name': name,
            })))
    def get(self, champ_id):
        self.render_form(models.Champ.get(champ_id))
    def post(self, champ_id):
        champ = models.Champ.get(champ_id)
        name = self.request.POST.get('name')
        if name:
            rally = champ.rally_set.filter('name = ', name).get()
            if not rally:
                rally = models.Rally(champ = champ, name = name)
            if rally_util.import_rally(rally):
                self.redirect('/admin/champ/' + champ_id + '/rally/' + str(rally.key()) + '/')
            else:
                self.render_form(champ, name = name, error = 'Roadbook not found')
        else:
            self.render_form(champ, error = 'Please enter a rally name')

class ReimportRallyHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        rally_util.import_rally(rally)
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class ImportFileRallyHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        data = self.request.POST.get('roadbook')
        if data is not None and data != '':
            rally = models.Rally.get(rally_id)
            rally.import_stages_csv(data.file)
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class ReimportStagesHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        rally_util.reimport_rally(rally)
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class ImportRallyOverallResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        ctx = rally_util.Context(rally.champ, rally)
        ctx.import_results()
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class ImportOfficialRallyOverallResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        rally_util.reimport_overall_results(rally)
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class ClearRallyResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        rally.clear_results()
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class ClearRallyOverallResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        rally.clear_overall_results()
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class DeleteRallyDriverResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        plugin_id = self.request.POST.get('plugin_id')
        if plugin_id:
            plugin_ids = rally_util.parse_plugin_ids(plugin_id)
            rally.delete_driver_results(plugin_ids)
            rally_util.flush_rally_results(rally)
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')

class DeleteRallyHandler(AdminFormHandler):
    def get(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        self.response.out.write(template.render(
            settings.admin_template_path('rally_delete.html'), create_props(self.request, {
                'title': 'Admin Console - Delete Rally',
                'object': rally,
            })))
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        if rally:
            rally.delete()
        self.redirect('/admin/champ/' + champ_id + '/')


class EditStageHandler(webapp.RequestHandler):
    def render_form(self, form):
        self.response.out.write(template.render(
            settings.admin_template_path('stage_edit.html'), create_props(self.request, {
                'title': 'Edit Stage',
                'form': form,
                'rally': form.instance.rally,
                'champ': form.instance.rally.champ,
            })))
    def get(self, champ_id, rally_id, stage_id):
        self.render_form(admin_forms.StageForm(instance = models.Stage.get(stage_id)))
    def post(self, champ_id, rally_id, stage_id):
        form = admin_forms.StageForm(self.request.POST, instance = models.Stage.get(stage_id))
        if form.is_valid():
            form.save()
            self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/')
        else:
            self.render_form(form)

class ClearStageResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id, stage_id):
        stage = models.Stage.get(stage_id)
        stage.clear_results()
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/#stages')

class ImportStageResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id, stage_id):
        stage = models.Stage.get(stage_id)
        ctx = rally_util.Context(stage.rally.champ, stage.rally, stage.nr)
        ctx.import_results()
        self.redirect('/admin/champ/' + champ_id + '/rally/' + rally_id + '/#stages')


class AddBlacklistedDriverHandler(webapp.RequestHandler):
    def post(self, champ_id):
        plugin_id = self.request.POST.get('plugin_id')
        if plugin_id:
            plugin_ids = rally_util.parse_plugin_ids(plugin_id)
            champ = models.Champ.get(champ_id)
            champ.blacklist(plugin_ids)
            rally_util.flush_champ_results(champ)
        self.redirect('/admin/champ/' + champ_id + '/')

class DeleteBlacklistedDriverHandler(webapp.RequestHandler):
    def get(self, champ_id, obj_id):
        obj = models.BlacklistedDriver.get(obj_id)
        if obj:
            obj.delete()
            champ = models.Champ.get(champ_id)
            rally_util.flush_champ_results(champ)
        self.redirect('/admin/champ/' + champ_id + '/')


class AddDriverHandler(ChampSubFormHandler):
    def render_form(self, form, champ):
        super(AddDriverHandler, self).render_form(form, champ, 'driver_add.html', 'Add Driver')
    def get(self, champ_id):
        champ = models.Champ.get(champ_id)
        self.render_form(admin_forms.DriverForm(), champ)
    def post(self, champ_id):
        champ = models.Champ.get(champ_id)
        form = admin_forms.DriverForm(self.request.POST, instance = models.Driver(champ = champ))
        if form.is_valid():
            form.save()
            rally_util.flush_champ_results(champ)
            self.redirect('/admin/champ/' + champ_id + '/')
        else:
            self.render_form(form, champ)

class EditDriverHandler(ChampSubFormHandler):
    def render_form(self, form):
        super(EditDriverHandler, self).render_form(form, form.instance.champ, 'driver_edit.html', 'Edit Driver')
    def get(self, champ_id, driver_id):
        self.render_form(admin_forms.DriverForm(instance = models.Driver.get(driver_id)))
    def post(self, champ_id, driver_id):
        form = admin_forms.DriverForm(self.request.POST, instance = models.Driver.get(driver_id))
        if form.is_valid():
            form.save()
            self.redirect('/admin/champ/' + champ_id + '/')
        else:
            self.render_form(form)

class DeleteDriverHandler(AdminFormHandler):
    def get(self, champ_id, driver_id):
        driver = models.Driver.get(driver_id)
        self.response.out.write(template.render(
            settings.admin_template_path('driver_delete.html'), create_props(self.request, {
                'title': 'Admin Console - Delete Driver',
                'object': driver,
            })))
    def post(self, champ_id, driver_id):
        driver = models.Driver.get(driver_id)
        if driver:
            driver.delete()
            rally_util.flush_champ_results(driver.champ)
        self.redirect('/admin/champ/' + champ_id + '/')
