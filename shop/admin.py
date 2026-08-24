from django.contrib import admin
from .models import *



class categoryAdmin(admin.ModelAdmin):
    list_display=('name','image','description')
admin.site.register(category,categoryAdmin)

class productAdmin(admin.ModelAdmin):
    list_display=('name','category','vendor','selling_price','quantity')
admin.site.register(product,productAdmin)

