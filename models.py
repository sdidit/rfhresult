from google.appengine.ext import db
from google.appengine.api import users
from django.conf import settings
import datetime

ALL_CLASSES = ('A8', 'A7', 'A6', 'A5', 'N4', 'N3', 'N2', 'N1')

class MyModel(db.Model):
    def __str__(self):
        return unicode(self).encode(settings.DEFAULT_CHARSET)

   
class ResultManager(MyModel):
    user = db.UserProperty(required = True)

    def find(self):
        return ResultManager.all().filter('user = ', self.user).get()
    
    def __unicode__(self):
        return self.user
    
class Member(MyModel):
    name = db.StringProperty(required = True)
    country = db.StringProperty(choices = ('be', 'de', 'es', 'fr', 'it', 'nl'), default = 'nl', required = True)

    def find(self):
        return Member.all().filter('name = ', self.name).get()

    def __unicode__(self):
        return self.name
    
class Champ(MyModel):
    name = db.StringProperty(required = True)
    plugin = db.StringProperty(required = True, choices = ('RSRBR', 'RBRTM'), default = 'RSRBR')
    car_classes = db.StringListProperty()
    external_link = db.LinkProperty()
#    points = db.ListProperty(int)

    def find(self):
        return Champ.all().filter('name = ', self.name).get()

    def get_driver(self, plugin_id):
        return self.driver_set.filter('plugin_id = ', plugin_id).get()
    
    def participants(self):
        return self.driver_set.filter('active = ', True)
    
    def plugin_ids(self):
        return set(map(lambda driver: driver.plugin_id, self.participants()))
        #dutch_members = list(Member.all().filter('country IN ', ('nl', 'be')))
        #return set(map(lambda driver: driver.plugin_id, self.driver_set.filter('member IN ', dutch_members)))
    
    def __unicode__(self):
        return self.name
    
class Driver(MyModel):
    member = db.ReferenceProperty(Member)
    champ = db.ReferenceProperty(Champ)
    active = db.BooleanProperty(default = True)
    plugin_id = db.StringProperty()
    car_class = db.StringProperty(choices = ALL_CLASSES, required = True, default = 'A8')
    car = db.StringProperty()

    def __unicode__(self):
        if self.member:
            return u'%s (%s)' % (self.plugin_id, unicode(self.member))
        return self.plugin_id
    
class Rally(MyModel):
    name = db.StringProperty(required = True)
    champ = db.ReferenceProperty(Champ)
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

