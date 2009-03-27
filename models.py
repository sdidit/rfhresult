from google.appengine.ext import db
from google.appengine.api import users
from django.conf import settings
import datetime

ALL_CLASSES = ('A8', 'A7', 'A6', 'A5', 'N4', 'N3', 'N2', 'N1')
ALL_COUNTRIES = ('-', 'be', 'ch', 'de', 'dk', 'es', 'fi', 'fr', 'hu', 'it', 'nl')
ALL_PLUGINS = ('RSRBR', 'RBRTM')


class MyModel(db.Model):
    def __str__(self):
        return unicode(self).encode(settings.DEFAULT_CHARSET)

   
class ResultManager(MyModel):
    user = db.UserProperty(required = True)

    def __unicode__(self):
        return self.user
    
class Member(MyModel):
    name = db.StringProperty(required = True)
    country = db.StringProperty(choices = ALL_COUNTRIES, default = 'nl', required = True)

    def __unicode__(self):
        return self.name
    
class Champ(MyModel):
    name = db.StringProperty(required = True)
    plugin = db.StringProperty(required = True, choices = ALL_PLUGINS, default = 'RSRBR')
    car_classes = db.StringListProperty()
    relevant_rally_count = db.IntegerProperty()
    external_link = db.LinkProperty()
    rules_link = db.LinkProperty()
#    points = db.ListProperty(int)

    def get_driver(self, plugin_id):
        return self.driver_set.filter('plugin_id = ', plugin_id).get()
    
    def participants(self, cls = None):
        members = self.driver_set.filter('active = ', True)
        if cls:
            members.filter('car_class = ', cls)
        return members
        #dutch_members = list(Member.all().filter('country IN ', ('nl', 'be')))
        #return set(map(lambda driver: driver.plugin_id, self.driver_set.filter('member IN ', dutch_members)))
    
    def plugin_id_driver_map(self):
        return dict(map(lambda driver: (driver.plugin_id, driver), self.participants()))
    
    def plugin_ids(self):
        return set(map(lambda driver: driver.plugin_id, self.participants()))
    
    def __unicode__(self):
        return self.name
    
class Driver(MyModel):
    member = db.ReferenceProperty(Member)
    champ = db.ReferenceProperty(Champ, required = True)
    active = db.BooleanProperty(default = True)
    plugin_id = db.StringProperty()
    car_class = db.StringProperty(choices = ALL_CLASSES, required = True, default = 'A8')
    car = db.StringProperty()

    def __unicode__(self):
        if self.member:
            return u'%s (%s)' % (self.plugin_id, unicode(self.member))
        return self.plugin_id
    
class Rally(MyModel):
    name = db.StringProperty()
    short_name = db.StringProperty()
    champ = db.ReferenceProperty(Champ, required = True)
    start_date = db.DateProperty()
    end_date = db.DateProperty()
    stage_count = db.IntegerProperty(default = 6)
    stage_names = db.StringListProperty()
    
    def __unicode__(self):
        return self.name
    
#class RallyResult(MyModel):
    #rally = db.ReferenceProperty(Rally)
    #driver = db.ReferenceProperty(Driver)
    #stage_times = db.ListProperty(long)

class StageResult(MyModel):
    driver = db.ReferenceProperty(Driver)
    rally = db.ReferenceProperty(Rally)
    stage = db.IntegerProperty()
    split1 = db.IntegerProperty()
    split2 = db.IntegerProperty()
    time = db.IntegerProperty()


def is_current_user_result_manager():
    return ResultManager.all().filter('user = ', users.get_current_user()).get() is not None

def base_user_props():
    return {
        'user': users.get_current_user(),
        'admin': users.is_current_user_admin(),
        'result_manager': is_current_user_result_manager(),
    }

