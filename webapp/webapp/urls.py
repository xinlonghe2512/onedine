"""
URL configuration for webapp project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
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
from django.conf import settings
from django.contrib import admin
from django.urls import path, include
from webapp.views import error_404, error_500, error_403, error_400
from django.conf.urls import handler404, handler500, handler403, handler400
from django.contrib.staticfiles.storage import staticfiles_storage
from django.views.generic.base import RedirectView

handler404 = error_404
handler500 = error_500
handler403 = error_403
handler400 = error_400

urlpatterns = [
    path('favicon.ico', RedirectView.as_view(url=staticfiles_storage.url('images/favicon.ico'))),

    path('', include('users.urls')),
    
    path('foodmenu/', include('foodmenu.urls')),
    
    path('order/', include('order.urls')),
    
    path('reservation/', include('reservation.urls')),
]



# Conditionally include admin URLs only in DEBUG mode
if settings.DEBUG:
    urlpatterns += [
        path('admin/', admin.site.urls),
    ]