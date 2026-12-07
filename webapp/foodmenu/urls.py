from django.urls import path

from . import views 

urlpatterns = [
    path('menumanage/', views.menu_manage , name='menumanage'),
    path('delete/<int:entry_id>/', views.delete_item, name='delete_item'),
    path('edit/<int:entry_id>/', views.edit_item, name='edit_item'),
    path('create', views.create_item, name='create_item')
]