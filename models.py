from google.appengine.ext import db
from google.appengine.api import users
from google.appengine.api import images
from django.conf import settings
import datetime
import urllib
import urllib2
import logging

ALL_CLASSES = ('A8', 'A7', 'A6', 'A5', 'N4', 'N3', 'N2', 'N1')
ALL_COUNTRIES = ('-', 'ad', 'ar', 'au', 'be', 'br', 'ca', 'ch', 'cz', 'de', 'dk', 'es', 'fi', 'fr', 'gr', 'hr', 'hu', 'ir', 'it', 'lv',
                 'mg', 'mq', 'mx', 'nl', 'no', 'pl', 'pt', 'ro', 'ru', 'se', 'si', 'tr', 'uk', 'us')
ALL_PLUGINS = ('RSRBR', 'RBRTM')

FILTER_ALL = {'value': 0, 'name': 'All'}
FILTER_RFH = {'value': 1, 'name': 'Rallying For Holland'}
ALL_FILTERS = (FILTER_ALL, FILTER_RFH)

RALLY_IMAGE_WIDTH = 350
RALLY_IMAGE_TYPE = images.PNG
RALLY_IMAGE_CONTENT_TYPE = "image/png"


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
    rsrbr_id = db.StringProperty()
    rbrtm_id = db.StringProperty()
    
    def __unicode__(self):
        return self.name
    
class Champ(MyModel):
    name = db.StringProperty(required = True)
    plugin = db.StringProperty(required = True, choices = ALL_PLUGINS, default = 'RSRBR')
    car_classes = db.StringListProperty(default = ALL_CLASSES)
    relevant_rally_count = db.IntegerProperty()
    external_link = db.LinkProperty()
    rules_link = db.LinkProperty()
    hidden = db.BooleanProperty(default = False)
#    points = db.ListProperty(int)

    def delete(self):
        for driver in self.driver_set:
            driver.delete()
        for rally in self.rally_set:
            rally.delete()
        super(Champ, self).delete()

    def get_driver(self, plugin_id):
        return self.driver_set.filter('plugin_id', plugin_id).get()
    
    def participants(self, cls = None):
        drivers = self.driver_set.filter('active', True)
        if cls:
            drivers.filter('car_class', cls)
        return drivers
        #dutch_members = list(Member.all().filter('country IN ', ('nl', 'be')))
        #return set(map(lambda driver: driver.plugin_id, self.driver_set.filter('member IN ', dutch_members)))
    
    def plugin_id_driver_map(self):
        return dict(map(lambda driver: (driver.plugin_id, driver), self.participants()))
    
    def plugin_ids(self):
        return set(map(lambda driver: driver.plugin_id, self.participants()))
    
    def generate_participants(self):
        curmembers = set(map(lambda d: d.member, self.participants()))
        pidname = self.plugin.lower() + '_id'
        members = filter(lambda m: m not in curmembers, Member.all().filter(pidname + ' != ', ''))
        car_class = self.car_classes[0]
        drivers = map(lambda m: Driver(champ = self, member = m, plugin_id = getattr(m, pidname), car_class = car_class), members)
        for d in drivers:
            d.put()
            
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
    stage_names = db.StringListProperty(default = ['SS' + str(n) for n in range(1, 7)])
    image_link = db.LinkProperty()
    image_data = db.BlobProperty()
    
    def delete(self):
        for stage in self.stage_set:
            stage.delete()
        super(Rally, self).delete()

    def stages(self):
        return self.stage_set.order('nr')
    
    def get_stage(self, nr):
        return nr and self.stage_set.filter('nr', nr).get()
    
    def generate_stages(self):
        stage_map = {}
        for stage in self.stage_set:
            stage_map[stage.nr] = stage
        stage_names = self.stage_names
        name_count = len(stage_names)
        for nr in range(1, self.stage_count + 1):
            stage = stage_map.get(nr)
            if not stage:
                stage = Stage(nr = nr, rally = self)
                if nr <= name_count:
                    stage.name = stage_names[nr - 1]
                else:
                    stage.name = 'SS' + str(nr)
                    stage_names.append(stage.name)
                stage.tyre_change = nr == 1
                stage_map[nr] = stage
                stage.put()
            elif nr <= name_count:
                stage_name = stage_names[nr - 1]
                if stage.name != stage_name:
                    stage.name = stage_name
                    stage.put()
        if len(stage_names) > name_count:
            self.stage_names = stage_names
            self.put()
            
    def import_stages(self, stages):
        stage_map = {}
        stage_names = []
        for stage in self.stage_set:
            stage_map[stage.nr] = stage
        for nr, sd in enumerate(stages):
            nr += 1
            stage = stage_map.get(nr)
            if not stage:
                stage = Stage(nr = nr, rally = self)
                stage_map[nr] = stage
            stage.import_stage(sd)
            stage_names.append(stage.name)
        if stage_names:
            self.stage_names = stage_names
            self.put()
            
    def import_image(self, data = None):
        try:
            if not data and self.image_link:
                data = urllib2.urlopen(self.image_link).read()
            if data:
                image = images.Image(data)
                # keep aspect ratio
                width = RALLY_IMAGE_WIDTH
                height = image.height * width / image.width
                image.resize(width, height)
                self.image_data = db.Blob(image.execute_transforms(RALLY_IMAGE_TYPE))
                return self.image_data
        except Exception, e:
            logging.exception('Could not import image: %s', e)
        return None

    def __unicode__(self):
        return self.name

class Stage(MyModel):
    nr = db.IntegerProperty(required = True)
    name = db.StringProperty()
    rbr_name = db.StringProperty()
    rally = db.ReferenceProperty(Rally, required = True)
    mod = db.StringProperty()
    weather = db.StringProperty()
    tyre_change = db.BooleanProperty(default = False)
    time_of_day = db.StringProperty()

    def import_stage(self, stage_data):
        stage_name, rbr_stage_name, mod, weather, tyre_change, time_of_day = stage_data
        self.name = stage_name or self.name
        self.rbr_name = rbr_stage_name or self.rbr_name
        self.mod = mod or self.mod or u'Normal'
        self.weather = weather or self.weather or u'Good'
        if tyre_change is not None:
            self.tyre_change = tyre_change
        elif self.tyre_change is None:
            self.tyre_change = nr == 1
        self.time_of_day = time_of_day or self.time_of_day or u'Day'
        self.put()

    def __unicode__(self):
        if self.rbr_name:
            return u'%s (%s)' % (self.name, self.rbr_name) if self.name else self.rbr_name
        return self.name or (u'SS%s' % self.nr)

#class RallyResult(MyModel):
    #rally = db.ReferenceProperty(Rally)
    #driver = db.ReferenceProperty(Driver)
    #stage_times = db.ListProperty(long)

#class StageResult(MyModel):
    #driver = db.ReferenceProperty(Driver)
    #rally = db.ReferenceProperty(Rally)
    #stage = db.IntegerProperty()
    #split1 = db.IntegerProperty()
    #split2 = db.IntegerProperty()
    #time = db.IntegerProperty()


def is_current_user_result_manager():
    return ResultManager.all().filter('user', users.get_current_user()).get() is not None

def base_user_props():
    return {
        'user': users.get_current_user(),
        'admin': users.is_current_user_admin(),
        'result_manager': is_current_user_result_manager(),
    }

