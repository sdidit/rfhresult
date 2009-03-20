from google.appengine.ext.db import djangoforms
import models


class ResultManagerForm(djangoforms.ModelForm):
    class Meta:
        model = models.ResultManager

class MemberForm(djangoforms.ModelForm):
    class Meta:
        model = models.Member

class ChampForm(djangoforms.ModelForm):
    class Meta:
        model = models.Champ

class RallyForm(djangoforms.ModelForm):
    class Meta:
        model = models.Rally
        exclude = ['champ']

class DriverForm(djangoforms.ModelForm):
    class Meta:
        model = models.Driver
        exclude = ['champ', 'car']
