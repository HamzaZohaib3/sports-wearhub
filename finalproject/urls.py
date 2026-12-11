"""
URL configuration for finalproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path
from django.views.static import serve
from home import views
from django.conf import settings

urlpatterns = [
    path('',views.home, name='home'),
    path('logout/',views.logout, name='logout'),
    path('cart/',views.cart, name= 'cart'),
    path('increase/<id>',views.increase, name= 'increase'),
    path('decrease/<id>',views.decrease, name= 'decrease'),
    path('remove_from_cart/<id>',views.remove_from_cart, name= 'remove_from_cart'),
    path('contact/',views.contact, name= 'contact'),
    path('about/',views.about, name= 'about'),
    path('orders/',views.orders, name= 'orders'),
    path('checkout/',views.checkout, name= 'checkout'),
    path("owner_order/", views.owner_order, name="owner_order"),
    path("owner_update_order/<int:id>/", views.owner_update_order, name="owner_update_order"),
    path('product/<str:category>/',views.products, name= 'product'),
    path('add_cart/<id>/',views.add_cart, name= 'add_cart'),
    path('owner/',views.owner, name= 'owner'),
    path('registration/',views.registration, name= 'registration'),
    path('choose-role/', views.choose_role, name='choose_role'),
    path('login/',views.login, name= 'login'),
    path('addproduct/',views.addproduct, name= 'addproduct'),
    path('inventory_management/',views.inventory_management, name= 'inventory_management'),
    path('delete/<id>/',views.delete, name= 'delete'),
    path('edit/<id>/',views.edit, name= 'edit'),
    path('admin/', admin.site.urls),
    path('media/<path:path>', serve, {'document_root': settings.MEDIA_ROOT}),
]
