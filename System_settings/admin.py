from django.contrib import admin

from django.contrib.auth.models import User,Permission,Group
from django.contrib.contenttypes.models import ContentType

from .users.models import Users

from .Menues.models import Menues


# Register your models here.

# admin.site.register(User)
admin.site.register(Permission)
admin.site.register(Menues)
admin.site.register(ContentType)

admin.site.register(Users)
