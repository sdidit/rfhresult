import datetime
from google.appengine.ext import webapp
from google.appengine.ext.webapp import template
from google.appengine.api import users
from google.appengine.api import mail
from google.appengine.api import xmpp
from django.core.paginator import ObjectPaginator, InvalidPage
from google.appengine.runtime import DeadlineExceededError
import settings
import models
import forms
import context
import time_util
import logging
from urllib import unquote

def create_props(request, ctx = None, more_props = None):
    p = models.extended_props(request)
    if ctx:
        p.update(ctx.props())
    if more_props:
        p.update(more_props)
    return p


def send_xmpp_message(msg):
    user_address = settings.ADMIN_EMAIL
    try:
        if xmpp.get_presence(user_address):
            status_code = xmpp.send_message(user_address, msg)
            if status_code != xmpp.NO_ERROR:
                logging.error('XMPP failed with status ' + str(status_code))
        #else:
            #xmpp.send_invite(user_address)
    except:
        pass

def make_context(request, champ = None, rally = None):
    cls = request.get('class')
    if cls and champ and not cls in champ.car_classes:
        cls = None
    flt = request.get('filter')
    try:
        flt = int(flt) if flt else 0
    except ValueError:
        flt = 0
    if rally is not None:
        stage = request.get('stage')
        try:
            ss = int(stage) if stage else 0
        except ValueError:
            ss = 0
        if rally and (ss < 0 or ss > rally.stage_count):
            ss = 0
    else:
        ss = 0
    return context.Context(champ, rally, ss, cls, flt)


class PageNotFoundHandler(webapp.RequestHandler):
    def get(self):
        self.error(404)
        p = create_props(self.request, None, {'title': 'Page Not Found'})
        self.response.out.write(template.render(settings.template_path('404.html'), p))

class LogoutHandler(webapp.RequestHandler):
    def get(self):
        self.redirect(users.create_logout_url('/'))

class LoginHandler(webapp.RequestHandler):
    def get(self):
        self.redirect(users.create_login_url('/'))


class MainHandler(webapp.RequestHandler):
    def get(self):
        self.response.out.write(template.render(settings.template_path('main.html'), create_props(self.request, None, {
            'title': 'Rallying For Holland Results',
            'in_progress': models.Rally.rallies_in_progress(),
            'future': models.Rally.rallies_in_future(3),
        })))

class UpcomingRalliesHandler(webapp.RequestHandler):
    def get(self):
        num = self.request.get('num')
        try:
            num = int(num) if num else 0
        except ValueError:
            num = 0
        width = self.request.get('width')
        try:
            width = int(width) if width else 0
        except ValueError:
            width = 0
        rallies = models.Rally.rallies_in_progress_or_future(num or 1)
        self.response.out.write(template.render(settings.template_path('mijnrally/upcoming_rallies.html'), create_props(self.request, None, {
            'title': 'Upcoming or in progress',
            'rallies': rallies,
            'width': width,
        })))

class MemberListHandler(webapp.RequestHandler):
    def get(self):
        ctx = make_context(self.request)
        self.response.out.write(template.render(settings.template_path('member_list.html'), create_props(self.request, ctx, {
            'title': 'Members',
            'members': models.Member.all().filter('retired', False).order('name'),
        })))

class MemberHandler(webapp.RequestHandler):
    def get(self, member_id):
        ctx = make_context(self.request)
        member = models.Member.get(member_id)
        drivers = filter(lambda d: d.champ.is_non_hidden(), member.driver_set.filter('active', True).order('champ'))
        for driver in drivers:
            driver.pos = ctx.driver_pos_str(driver)
        self.response.out.write(template.render(settings.template_path('member.html'), create_props(self.request, ctx, {
            'title': unicode(member),
            'member': member,
            'drivers': drivers,
        })))

class TeamListHandler(webapp.RequestHandler):
    def get(self):
        ctx = make_context(self.request)
        self.response.out.write(template.render(settings.template_path('team_list.html'), create_props(self.request, ctx, {
            'title': 'Teams',
            'teams': models.Team.all().order('name'),
        })))

class TeamBannerHandler(webapp.RequestHandler):
    def get(self, obj_id):
        team = models.Team.get(obj_id)
        if team.banner:
            self.response.headers['Content-Type'] = models.TEAM_IMAGE_CONTENT_TYPE
            self.response.headers['max-age'] = str(3 * time_util.SECS_IN_DAY)
            self.response.out.write(team.banner)

class StageRankHandler(webapp.RequestHandler):
    def get(self, stage_id):
        try:
            rbr_name = ''
            car = None
            try:
                stage = models.Stage.get(stage_id)
                rbr_name = stage.rbr_name
                car = stage.rally.champ.fixed_car
            except:
                rbr_name = unquote(stage_id)
            rank = models.get_rank_by_stage(rbr_name, car)
            ctx = make_context(self.request)
            title = 'Fastest stage times for ' + rbr_name
            if car:
                title += ' with ' + car
            self.response.out.write(template.render(
                settings.template_path('stage_rank.html'), create_props(self.request, ctx, {
                    'title': title,
                    'results': rank,
                })))
        except DeadlineExceededError:
            self.response.clear()
            self.response.set_status(500, "This operation could not be completed in time...")

class TeamCupStandingsHandler(webapp.RequestHandler):
    def get(self):
        ctx = make_context(self.request)
        standings = ctx.team_standings_with_charts()
##        if len(standings):
##            count = len(standings[0].rallies);
##            page_size = 8
##            s = []
##            for i in range(0, count, page_size):
##                for teamcup in standings:
##                    
                
        self.response.out.write(template.render(settings.template_path('teamcup_standings.html'), create_props(self.request, ctx, {
            'title': 'Team Cups',
            'standings': standings,
        })))

class TeamCupTopStandingsHandler(webapp.RequestHandler):
    def get(self):
        if False:
            try:
                ctx = make_context(self.request)
                num = self.request.get('num')
                try:
                    num = int(num) if num else 0
                except ValueError:
                    num = 0
                standings = ctx.top_n_teamcup_standings(num)
                self.response.out.write(template.render(
                    settings.template_path('mijnrally/teamcup_top_standings.html'), create_props(self.request, ctx, {
                        'title': 'Team Cup Standings',
                        'standings': standings,
                        'top': num,
                    })))
            except DeadlineExceededError:
                self.response.clear()
                self.response.set_status(500, "This operation could not be completed in time...")

class ChampListHandler(webapp.RequestHandler):
    def get(self):
        ctx = make_context(self.request)
        self.response.out.write(template.render(settings.template_path('champ_list.html'), create_props(self.request, ctx, {
            'title': 'Championships',
            'champs': models.Champ.non_hidden_champs(),
        })))

class ChampStandingsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        try:
            champ = models.Champ.get(obj_id)
            ctx = make_context(self.request, champ)
            #send_xmpp_message("Someone is looking at the %s (%s) standings: %s" % (champ, ctx, str(self.request.remote_addr)))
            self.response.out.write(template.render(
                settings.template_path('champ_standings.html'), create_props(self.request, ctx, {
                    'title': unicode(champ),
                    'rallies': champ.rallies(),
                    'standings': ctx.cached_standings(),
                    'top3': champ.closed and ctx.top_three_standings(),
                    'chart_url': ctx.standings_line_chart(),
                })))
        except DeadlineExceededError:
            self.response.clear()
            self.response.set_status(500, "This operation could not be completed in time...")

class ChampTopStandingsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        try:
            champ = models.Champ.get(obj_id)
            ctx = make_context(self.request, champ)
            ctx.flt = 1
            ctx.cls = None
            num = self.request.get('num')
            try:
                num = int(num) if num else 0
            except ValueError:
                num = 0
            standings = ctx.top_n_standings(num)
            self.response.out.write(template.render(
                settings.template_path('mijnrally/champ_top_standings.html'), create_props(self.request, ctx, {
                    'title': unicode(champ),
                    'standings': standings,
                    'top': num,
                })))
        except DeadlineExceededError:
            self.response.clear()
            self.response.set_status(500, "This operation could not be completed in time...")

# redirects to new url
class RawChampStandingsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        cls = self.request.get('class') or ''
        self.redirect('/champ/%s/?class=%s?filter=0' % (obj_id, cls))

class ChampDriversHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        ctx = make_context(self.request, champ)
        self.response.out.write(template.render(
            settings.template_path('champ_drivers.html'), create_props(self.request, ctx, {
                'title': unicode(champ),
                'filters': (models.FILTER_RFH,), # override with only RFH filter
                'rallies': champ.rallies(),
                'drivers': champ.participants(cls = ctx.cls).order('plugin_id'),
            })))

class ChampResultsHandler(webapp.RequestHandler):
    def get(self, obj_id):
        champ = models.Champ.get(obj_id)
        ctx = make_context(self.request, champ)
        self.response.out.write(template.render(
            settings.template_path('champ_results.html'), create_props(self.request, ctx, {
                'title': unicode(champ),
                'rallies': champ.rallies(),
            })))


class RallyHandler(webapp.RequestHandler):
    def get(self, rally_id):
        rally = models.Rally.get(rally_id)
        champ = rally.champ
        ctx = make_context(self.request, champ, rally)
        self.response.out.write(template.render(
            settings.template_path('rally_roadbook.html'), create_props(self.request, ctx, {
                'title': unicode(champ),
            })))


class RallyResultsHandler(webapp.RequestHandler):
    def get(self, rally_id):
        try:
            rally = models.Rally.get(rally_id)
            champ = rally.champ
            ctx = make_context(self.request, champ, rally)
            self.response.out.write(template.render(
                settings.template_path('rally_results.html'), create_props(self.request, ctx, {
                    'title': unicode(champ),
                    'results': ctx.cached_results(),
                    'team_results': ctx.team_results(),
                    'provisional': False,
                })))
        except DeadlineExceededError:
            self.response.clear()
            self.response.set_status(500, "This operation could not be completed in time...")

class RallyTopResultsHandler(webapp.RequestHandler):
    def get(self, rally_id = None):
        try:
            if rally_id is not None:
                rally = models.Rally.get(rally_id)
            else:
                rallies = models.Rally.rallies_in_past(1)
                if rallies:
                    rally = rallies[0]
                else:
                    self.response.clear()
                    self.response.set_status(404, "Rally not found")
                    return
            champ = rally.champ
            ctx = make_context(self.request, champ, rally)
            ctx.flt = 1
            ctx.cls = None
            num = self.request.get('num')
            try:
                num = int(num) if num else 0
            except ValueError:
                num = 0
            results = ctx.cached_results()
            if num and num < len(results):
                results = results[:num]
            self.response.out.write(template.render(
                settings.template_path('mijnrally/rally_top_results.html'), create_props(self.request, ctx, {
                    'title': unicode(champ),
                    'results': results,
                })))
        except DeadlineExceededError:
            self.response.clear()
            self.response.set_status(500, "This operation could not be completed in time...")


class RallyLiveResultsHandler(webapp.RequestHandler):
    def get(self, rally_id):
        rally = models.Rally.get(rally_id)
        if rally.are_live_results_available():
            try:
                champ = rally.champ
                ctx = make_context(self.request, champ, rally)
                self.response.out.write(template.render(
                    settings.template_path('rally_results.html'), create_props(self.request, ctx, {
                        'title': unicode(champ),
                        'results': ctx.live_results(),
                        'provisional': True,
                    })))
            except DeadlineExceededError:
                self.response.clear()
                self.response.set_status(500, "This operation could not be completed in time...")
        else:
            self.error(404)

class RallyImageHandler(webapp.RequestHandler):
    def get(self, obj_id):
        rally = models.Rally.get(obj_id)
        if rally.image_data:
            self.response.headers['Content-Type'] = models.RALLY_IMAGE_CONTENT_TYPE
            self.response.headers['max-age'] = str(3 * time_util.SECS_IN_DAY)
            self.response.out.write(rally.image_data)

# redirects to new url
class OldRallyResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id):
        cls = self.request.get('class') or ''
        stage = self.request.get('stage') or ''
        self.redirect('/rally/%s/results/?class=%s&filter=1&stage=%s' % (rally_id , cls, stage))

# redirects to new url
class RawRallyResultsHandler(webapp.RequestHandler):
    def get(self, champ_id, rally_id):
        cls = self.request.get('class') or ''
        stage = self.request.get('stage') or ''
        self.redirect('/rally/%s/results/?class=%s&filter=0&stage=%s' % (rally_id , cls, stage))

class CSVRallyResultsHandler(webapp.RequestHandler):
    def get(self, rally_id, name):
        rally = models.Rally.get(rally_id)
        champ = rally.champ
        ctx = make_context(self.request, champ, rally)
        self.response.headers['Content-Type'] = 'text/csv'
        results = ctx.csv_results()
        for result in results:
            self.response.out.write(', '.join(result) + '\r\n')

class XMLChampStandingsHandler(webapp.RequestHandler):
    def get(self, champ_id, name):
        champ = models.Champ.get(champ_id)
        ctx = make_context(self.request, champ)
        num = self.request.get('num')
        try:
            num = int(num) if num else 0
        except ValueError:
            num = 0
        self.response.headers['Content-Type'] = 'text/xml'
        standings = ctx.xml_standings()
        if 0 < num < len(standings):
            standings = standings[:num]
        out = self.response.out
        out.write('<?xml version="1.0" encoding="UTF-8" ?>\n')
        out.write('<champ name="' + champ.name + '">\n')
        out.write('  <standings>\n')
        for standing in standings:
            pos, name, country, points = standing
            out.write('    <entry>\n')
            out.write('      <pos>' + pos + '</pos>\n')
            out.write('      <name>' + name + '</name>\n')
            out.write('      <country>' + country + '</country>\n')
            out.write('      <points>' + str(points) + '</points>\n')
            out.write('    </entry>\n')
        out.write('  </standings>\n')
        out.write('</champ>\n')

#gadget = """
#<?xml version="1.0" encoding="UTF-8" ?>
#<Module>
    #<ModulePrefs title="_IG_FetchXmlContent Example" scrolling="true"/>
    #<UserPref name="mycalories" display_name="Calorie limit" default_value="800"/>
    #<UserPref name="mychoice" display_name="Show Descriptions" datatype="bool" default_value="false"/>
    #<Content type="html">
#<![CDATA[

    #<div id="content_div"></div>

    #<script type="text/javascript">
    #function displayMenu() {
    #// XML breakfast menu data
            #var url = "http://rfhresult.appspot.com/champ/aglyZmhyZXN1bHRyDAsSBUNoYW1wGPMHDA/xml/standings.xml?class=&filter=1&num=10";

            #var prefs = new _IG_Prefs(__MODULE_ID__);
            #// calorie limit set by user
            #var calorieLimit = prefs.getString("mycalories");
    #var description = prefs.getBool("mychoice");

    #_IG_FetchXmlContent(url, function (response) {
            #if (response == null || typeof(response) != "object" || response.firstChild == null) {
            #_gel("content_div").innerHTML = "<i>Invalid data.</i>";
            #return;
        #}

                #// Start building HTML string that will be displayed in <div>.
        #// Set the style for the <div>.
                #var html = "<div style='padding: 5px;background-color: #ccf;font-family:Arial, Helvetica;" +
                    #"text-align:left;font-size:90%'>";

        #// Set style for title.
        #html +="<div style='text-align:center; font-size: 120%; color: yellow; " +
                #"font-weight: 700;'>";

        #// Display menu title. Use getElementsByTagName() to retrieve the <menu> element.
        #// Since there is only one menu element in the file,
        #// you can get to it by accessing the item at index "0".
        #// You can then use getAttribute to get the text associated with the
        #// menu "title" attribute.
        #var title = response.getElementsByTagName("champ").item(0).getAttribute("name");

        #// Alternatively, you could retrieve the title by getting the menu element node
        #// and calling the "attributes" function on it. This returns an array
        #// of the element node's attributes. In this case, there is only one
        #// attribute (title), so you can display the value for the attribute at
        #// index 0. For example:
        #//
        #// var title = response.getElementsByTagName("champ").item(0).attributes.item(0).nodeValue;

                #// Append the title to the HTML string.
                #//html += title + "</font></h3>";

        #// Append the title to the HTML string.
        #html += title + "</div><br>";

        #// Get a list of the <food> element nodes in the file
        #var itemList = response.getElementsByTagName("entry");
        #// Loop through all <food> nodes
        #for (var i = 0; i < itemList.length ; i++) {
                    #// For each <food> node, get child nodes.
                    #var nodeList = itemList.item(i).childNodes;
                    #// Loop through child nodes. Extract data from the text nodes that are
                    #// the children of the associated name, price, and calories element nodes.
            #for (var j = 0; j < nodeList.length ; j++) {
                #var node = nodeList.item(j);
                #if (node.nodeName == "pos") {
                    #var pos  = node.firstChild.nodeValue;
                #}
                #if (node.nodeName == "name") {
                    #var name  = node.firstChild.nodeValue;
                #}
                #if (node.nodeName == "points") {
                    #var points  = node.firstChild.nodeValue;
                #}
                    #// If the user chose to display descriptions and
                    #// the nodeName is "#cdata-section", grab the
                    #// contents of the description CDATA for display.
                    #if (node.nodeName == "description" && description==true)
                    #{
                    #if (node.firstChild.nodeName == "#cdata-section")
                        #var data = node.firstChild.nodeValue;
                    #}
                        #}

                #// Append extracted data to the HTML string.
                            #html += "<b>";
                            #html += pos;
                            #html += "</b><br>";
                            #html += "<i>";
                            #html += name;
                            #html += "</i><br>";
                #html += "&emsp;";
                #html += points;
                #html += "<br>";

                #// If user has chosen to display descriptions
                #if (description==true)
                #{
                    #html += "<i>" + data + "</i><br>";
                #}

        #}
        #html += "</div>";

                #// Display HTML string in <div>
                #_gel('content_div').innerHTML = html;
            #});
    #}

    #_IG_RegisterOnloadHandler(displayMenu);
    #</script>

    #]]>
    #</Content>
    #</Module>
#"""
