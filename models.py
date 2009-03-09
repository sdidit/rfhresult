from google.appengine.ext import db
from google.appengine.api import users
import datetime

class ResultManager(db.Model):
    user = db.UserProperty(required = True)

    def find(self):
        return ResultManager.all().filter('user = ', self.user).get()
    
    def __str__(self):
        return self.user
    
class Member(db.Model):
    name = db.StringProperty(required = True)

    def find(self):
        return Member.all().filter('name = ', self.name).get()

    def __str__(self):
        return self.name
    
class Champ(db.Model):
    name = db.StringProperty(required = True)

    def find(self):
        return Champ.all().filter('name = ', self.name).get()
    
    def __str__(self):
        return self.name
    
class Driver(db.Model):
    name = db.StringProperty(required = True)
    member = db.ReferenceProperty(Member)
    champ = db.ReferenceProperty(Champ)
    reg_id = db.StringProperty()
    car_class = db.StringProperty()

    def __str__(self):
        return self.name
    
class Rally(db.Model):
    name = db.StringProperty(required = True)
    champ = db.ReferenceProperty(Champ)
    start_date = db.DateProperty()
    end_date = db.DateProperty()
    stage_count = db.IntegerProperty(default = 6)
    stage_names = db.StringListProperty()
    
    def __str__(self):
        return self.name
    
class RallyResult(db.Model):
    rally = db.ReferenceProperty(Rally)
    driver = db.ReferenceProperty(Driver)
    stage_times = db.ListProperty(long)
    
    
def is_current_user_result_manager():
    return ResultManager.all().filter('user = ', users.get_current_user()).get() is not None

def base_user_props():
    return {
        'user': users.get_current_user(),
        'admin': users.is_current_user_admin(),
        'result_manager': is_current_user_result_manager(),
    }

