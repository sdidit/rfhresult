from google.appengine.ext.db import djangoforms
import models

class RallyResultForm(djangoforms.ModelForm):
    class Meta:
        model = models.RallyResult

