from django.contrib import admin
from .models import *

# Register your models here.
admin.site.register(Customuser)
admin.site.register(product)
admin.site.register(cart_model)
admin.site.register(order)
admin.site.register(order_item)
admin.site.register(contact_us)
admin.site.register(ProductVariation)
admin.site.register(UserAddress)