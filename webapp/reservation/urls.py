from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='reservation'),
    path('create/',views.create_reservation,name = 'create_reservation'),
    path('delete/<int:entry_id>/',views.delete_reservation, name = 'delete_reservation'),
    path('edit/<int:entry_id>/',views.edit_reservation, name = 'edit_reservation'),
    
    # Ivan Paths
    path('staff_reservation/search/', views.search_reservations , name='search_reservations'),
    path('staff_reservation/', views.management_view_reservation, name='management_view_reservation'),
    path('staff_reservation/update/<int:reservation_id>/', views.update_reservationStatus, name='update_reservationStatus'),
]