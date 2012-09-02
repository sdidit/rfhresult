import logging

try:
  # Bypass Django's safe_join for template paths since App Engine sandboxes the
  # filesystem anyway, and safe_join won't allow relative includes because
  # webapp.template always sets the template's parent directory as the "root",
  # rather than the app's real root directory.
  from django.utils import _os
  import os
  _os.safe_join = os.path.join
except ImportError:
  pass  # App is using a version of Django that doesn't use safe_join, it's OK.

from google.appengine.ext import webapp
from google.appengine.api import memcache
from google.appengine.api import users
from google.appengine.api import mail
from google.appengine.ext.webapp import template
from google.appengine.ext.db import djangoforms
import settings
import models
import admin_forms
import context
import time_util

ADMIN_URL = '/admin/'

MAIL_BODY = """
Beste %s,

Je moet je replays opsturen voor de %s rally!

Zie %s

Groeten van mijnrally.nl Rally Center
"""

##def notify_result_manager_added(user):
##    from google.appengine.api import mail
##    mail.send_mail(sender='sdidit@gmail.com',
##              to="mijnrally.nl Rally Center Admin <sdidit@gmail.com>",
##              subject="[mijnrally.nl] A result manager has been added",
##              body="%s with email address %s has been added as a result manager.\n"
##              % (user, user.email()))
##
##def notify_result_manager_deleted(user):
##    from google.appengine.api import mail
##    mail.send_mail(sender='sdidit@gmail.com',
##              to="mijnrally.nl Rally Center Admin <sdidit@gmail.com>",
##              subject="[mijnrally.nl] A result manager has been deleted",
##              body="%s with email address %s has been deleted as a result manager.\n"
##              % (user, user.email()))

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

def team_url(team_id = None):
    if team_id:
        return '%steam/%s/' % (ADMIN_URL, team_id)
    return ADMIN_URL + 'team/'

def champ_url(champ_id = None):
    if champ_id:
        return '%schamp/%s/' % (ADMIN_URL, champ_id)
    return ADMIN_URL + 'champ/'

def rally_url(champ_id, rally_id):
    return '%srally/%s/' % (champ_url(champ_id), rally_id)


# base form for admin forms
class AdminFormHandler(webapp.RequestHandler):
    def render_form(self, form, tmpl, title, cancel_url = ''):
        self.response.out.write(template.render(
            settings.admin_template_path(tmpl), create_props(self.request, {
                'title': title,
                'form': form,
                'cancel_url': ADMIN_URL + cancel_url,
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
        self.redirect(ADMIN_URL)

class CheckRacesHandler(webapp.RequestHandler):
    def get(self):
        import plugin.rsrbr_2012
        race_checks = plugin.rsrbr_2012.race_checks()
        url, checks = race_checks
        #testing: checks.append(('Hellendoorn', ['1972']))
        if checks:
            members = models.Member.all().filter('rsrbr_id !=', '')
            if members:
                member_map = dict([(member.rsrbr_id, member) for member in members])
                for check in checks:
                    rally, nrs = check
                    for nr in nrs:
                        member = member_map.get(nr)
                        if member and not member.retired and member.email_address:
                            mail.send_mail(sender = settings.ADMIN_EMAIL,
                                           to = "%s <%s>" % (member.name, member.email_address),
                                           subject = "Replays opsturen voor %s" % rally,
                                           body = MAIL_BODY % (member.name, rally, url))

##class ResultManagerListHandler(webapp.RequestHandler):
##    def get(self):
##        self.response.out.write(template.render(
##            settings.admin_template_path('manager_list.html'), create_props(self.request, {
##                'title': 'Admin Console - Result Manager List',
##                'objects': models.ResultManager.all().order('user'),
##            })))
##
##class AddResultManagerHandler(AdminFormHandler):
##    def render_form(self, form):
##        super(AddResultManagerHandler, self).render_form(form, 'manager_add.html', 'Add Result Manager')
##    def get(self):
##        self.render_form(admin_forms.ResultManagerForm())
##    def post(self):
##        form = admin_forms.ResultManagerForm(self.request.POST)
##        if form.is_valid():
##            obj = form.save()
##            notify_result_manager_added(obj.user)
##            self.redirect('/admin/manager/')
##        else:
##            self.render_form(form)
##
##class DeleteResultManagerHandler(webapp.RequestHandler):
##    def post(self, obj_id):
##        obj = models.ResultManager.get(obj_id)
##        if obj:
##            obj.delete()
##            notify_result_manager_deleted(obj.user)
##        self.redirect('/admin/manager/')


class MemberListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.admin_template_path('member_list.html'), create_props(self.request, {
                'title': 'Admin Console - Member List',
                'objects': models.Member.all().order('name'),
            })))

class AddMemberHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddMemberHandler, self).render_form(form, 'generic_add.html', 'Add Member', 'member/')
    def get(self):
        self.render_form(admin_forms.MemberForm())
    def post(self):
        form = admin_forms.MemberForm(self.request.POST)
        if form.is_valid():
            form.save()
            self.redirect(ADMIN_URL + 'member/')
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
            self.redirect(ADMIN_URL + 'member/')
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
        self.redirect(ADMIN_URL + 'member/')


class TeamListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.admin_template_path('team_list.html'), create_props(self.request, {
                'title': 'Admin Console - Team List',
                'objects': models.Team.all().order('name'),
            })))

class AddTeamHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddTeamHandler, self).render_form(form, 'generic_add.html', 'Add Team', 'team/')
    def get(self):
        self.render_form(admin_forms.TeamForm())
    def post(self):
        form = admin_forms.TeamForm(self.request.POST)
        if form.is_valid():
            form.save()
            self.redirect(ADMIN_URL + 'team/')
        else:
            self.render_form(form)

class EditTeamHandler(webapp.RequestHandler):
    def render_form(self, form):
        self.response.out.write(template.render(
            settings.admin_template_path('team_edit.html'), create_props(self.request, {
                'title': 'Edit Team',
                'form': form,
                'team_members': form.instance.teammember_set,
                'image_width': models.TEAM_IMAGE_WIDTH,
                'image_height': models.TEAM_IMAGE_HEIGHT,
            })))
    def get(self, team_id):
        self.render_form(admin_forms.TeamForm(instance = models.Team.get(team_id)))
    def post(self, team_id):
        form = admin_forms.TeamForm(self.request.POST, instance = models.Team.get(team_id))
        if form.is_valid():
            form.save()
            self.redirect(ADMIN_URL + 'team/')
        else:
            self.render_form(form)

class TeamBannerHandler(webapp.RequestHandler):
    def get(self, team_id):
        team = models.Team.get(team_id)
        if team.banner:
            self.response.headers['Content-Type'] = models.TEAM_IMAGE_CONTENT_TYPE
            self.response.out.write(team.banner)

class TeamBannerImportHandler(webapp.RequestHandler):
    def post(self, team_id):
        team = models.Team.get(team_id)
        data = self.request.POST.get('image')
        if data is not None and data != u'':
            if team.import_banner(data.file.read()):
                team.put()
        else:
            # clear image
            team.banner = None
            team.put()
        self.redirect(team_url(team_id))

class TeamSubFormHandler(webapp.RequestHandler):
    def render_form(self, form, team, tmpl, title):
        self.response.out.write(template.render(
            settings.admin_template_path(tmpl), create_props(self.request, {
                'title': title,
                'form': form,
                'team': team,
            })))

class AddTeamMemberHandler(TeamSubFormHandler):
    def render_form(self, form, team):
        super(AddTeamMemberHandler, self).render_form(form, team, 'team_member_add.html', 'Add Team Member')
    def get(self, team_id):
        team = models.Team.get(team_id)
        self.render_form(admin_forms.TeamMemberForm(), team)
    def post(self, team_id):
        team = models.Team.get(team_id)
        form = admin_forms.TeamMemberForm(self.request.POST, instance = models.TeamMember(team = team))
        if form.is_valid():
            form.save()
            context.flush_team_standings(team)
            self.redirect(team_url(team_id))
        else:
            self.render_form(form, team)

class DeleteTeamMemberHandler(AdminFormHandler):
    def get(self, team_id, team_member_id):
        team_member = models.TeamMember.get(team_member_id)
        self.response.out.write(template.render(
            settings.admin_template_path('team_member_delete.html'), create_props(self.request, {
                'title': 'Admin Console - Delete Team Member',
                'object': team_member,
            })))
    def post(self, team_id, team_member_id):
        team_member = models.TeamMember.get(team_member_id)
        if team_member:
            team_member.delete()
            context.flush_team_standings(team_member.team)
        self.redirect(team_url(team_id))

class EditTeamMemberHandler(TeamSubFormHandler):
    def render_form(self, form):
        super(EditTeamMemberHandler, self).render_form(form, form.instance.team, 'team_member_edit.html', 'Edit Team Member')
    def get(self, team_id, team_member_id):
        self.render_form(admin_forms.TeamMemberForm(instance = models.TeamMember.get(team_member_id)))
    def post(self, team_id, team_member_id):
        form = admin_forms.TeamMemberForm(self.request.POST, instance = models.TeamMember.get(team_member_id))
        if form.is_valid():
            form.save()
            self.redirect(team_url(team_id))
        else:
            self.render_form(form)

class AddTeamCupHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddTeamCupHandler, self).render_form(form, 'generic_add.html', 'Add Team Cup', 'champ/')
    def get(self):
        self.render_form(admin_forms.TeamCupForm())
    def post(self):
        form = admin_forms.TeamCupForm(self.request.POST)
        if form.is_valid():
            form.save()
            self.redirect(ADMIN_URL + 'champ/')
        else:
            self.render_form(form)

class ChampListHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(
            settings.admin_template_path('champ_list.html'), create_props(self.request, {
                'title': 'Admin Console - Championship List',
                'champs': models.Champ.all().order('name'),
                'teamcups': models.TeamCup.all().order('name'),
            })))

class AddChampHandler(AdminFormHandler):
    def render_form(self, form):
        super(AddChampHandler, self).render_form(form, 'generic_add.html', 'Add Championship', 'champ/')
    def get(self):
        self.render_form(admin_forms.ChampForm())
    def post(self):
        form = admin_forms.ChampForm(self.request.POST)
        if form.is_valid():
            champ = form.save()
            champ.generate_participants()
            champ_id = str(champ.key())
            self.redirect(champ_url(champ_id))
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
        champ = models.Champ.get(champ_id)
        form = admin_forms.ChampForm(self.request.POST, instance = champ)
        if form.is_valid():
            form.save()
            context.flush_standings(champ)
            self.redirect(champ_url())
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
            context.flush_standings(champ)
            rally_id = str(rally.key())
            self.redirect(rally_url(champ_id, rally_id))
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
            context.flush_rally_results(rally)
            self.redirect(champ_url(champ_id))
        else:
            self.render_form(form)

class ImportFileRallyHandler(webapp.RequestHandler):
    def post(self, champ_id):
        champ = models.Champ.get(champ_id)
        data = self.request.POST.get('roadbook')
        rally = None
        if data is not None and data != '':
            rally = champ.import_roadbook_csv(data.file)
        if rally:
            self.redirect(rally_url(champ_id, str(rally.key())))
        else:
            self.redirect(champ_url(champ_id))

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
            if context.import_rally(rally):
                rally_id = str(rally.key())
                self.redirect(rally_url(champ_id, rally_id))
            else:
                self.render_form(champ, name = name, error = 'Roadbook not found')
        else:
            self.render_form(champ, error = 'Please enter a rally name')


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
        self.redirect(rally_url(champ_id, rally_id))

class ReimportRallyHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        context.import_rally(rally)
        self.redirect(rally_url(champ_id, rally_id))

class ReimportStagesHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        context.reimport_rally(rally)
        self.redirect(rally_url(champ_id, rally_id))

class ImportRallyOverallResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        ctx = context.Context(rally.champ, rally)
        ctx.import_results()
        self.redirect(rally_url(champ_id, rally_id))

class ImportOfficialRallyOverallResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        context.reimport_overall_results(rally)
        self.redirect(rally_url(champ_id, rally_id))

class ClearRallyResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        rally.clear_results()
        self.redirect(rally_url(champ_id, rally_id))

class ClearRallyOverallResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        rally.clear_overall_results()
        self.redirect(rally_url(champ_id, rally_id))

class DeleteRallyDriverResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        plugin_id = self.request.POST.get('plugin_id')
        if plugin_id:
            plugin_ids = context.parse_plugin_ids(plugin_id)
            rally.delete_driver_results(plugin_ids)
            context.flush_rally_results(rally)
        self.redirect(rally_url(champ_id, rally_id))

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
        self.redirect(champ_url(champ_id))

class FlushRallyResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id):
        rally = models.Rally.get(rally_id)
        context.flush_rally_results(rally)
        self.redirect(rally_url(champ_id, rally_id))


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
            self.redirect(rally_url(champ_id, rally_id))
        else:
            self.render_form(form)

class ClearStageResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id, stage_id):
        stage = models.Stage.get(stage_id)
        stage.clear_results()
        self.redirect(rally_url(champ_id, rally_id) + '#stages')

class ImportStageResultsHandler(webapp.RequestHandler):
    def post(self, champ_id, rally_id, stage_id):
        stage = models.Stage.get(stage_id)
        ctx = context.Context(stage.rally.champ, stage.rally, stage.nr)
        ctx.import_results()
        self.redirect(rally_url(champ_id, rally_id) + '#stages')

class AddBlacklistedDriverHandler(webapp.RequestHandler):
    def post(self, champ_id):
        plugin_id = self.request.POST.get('plugin_id')
        if plugin_id:
            plugin_ids = context.parse_plugin_ids(plugin_id)
            champ = models.Champ.get(champ_id)
            champ.blacklist(plugin_ids)
            context.flush_champ_results(champ)
        self.redirect(champ_url(champ_id))

class DeleteBlacklistedDriverHandler(webapp.RequestHandler):
    def get(self, champ_id, obj_id):
        obj = models.BlacklistedDriver.get(obj_id)
        if obj:
            obj.delete()
            champ = models.Champ.get(champ_id)
            context.flush_champ_results(champ)
        self.redirect(champ_url(champ_id))

class FlushChampResultsHandler(webapp.RequestHandler):
    def get(self, champ_id):
        champ = models.Champ.get(champ_id)
        context.flush_champ_results(champ)
        self.redirect(champ_url(champ_id))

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
            context.flush_champ_results(champ, form.instance.start_date)
            self.redirect(champ_url(champ_id))
        else:
            self.render_form(form, champ)

class GenerateDriversHandler(webapp.RequestHandler):
    def post(self, champ_id):
        champ = models.Champ.get(champ_id)
        champ.generate_participants()
        self.redirect(champ_url(champ_id))

class EditDriverHandler(ChampSubFormHandler):
    def render_form(self, form):
        super(EditDriverHandler, self).render_form(form, form.instance.champ, 'driver_edit.html', 'Edit Driver')
    def get(self, champ_id, driver_id):
        self.render_form(admin_forms.DriverForm(instance = models.Driver.get(driver_id)))
    def post(self, champ_id, driver_id):
        form = admin_forms.DriverForm(self.request.POST, instance = models.Driver.get(driver_id))
        if form.is_valid():
            form.save()
            self.redirect(champ_url(champ_id))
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
            context.flush_champ_results(driver.champ, driver.start_date)
            driver.delete()
        self.redirect(champ_url(champ_id))
