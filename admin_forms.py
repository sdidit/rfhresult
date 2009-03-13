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

    #def save(self, commit = True):
        #super(self, RallyForm).save(commit)
        