from django.urls import path
from . import views

urlpatterns = [
    # Order paths
    path('', views.order_menu, name='order_menu'),
    path('order_history/', views.order_history, name='order_history'),
    
    # Cart paths
    path('cart_summary/', views.cart_summary, name='cart_summary'),
    path('cart_summary/add/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart_summary/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart_summary/update/<int:item_id>/', views.update_cart, name ="update_cart"),
    
    # Confirm order and move cart items to Order table
    path('cart_summary/confirm/', views.cart_to_order, name='cart_to_order'),
    
    # View and Update Order Status
    path('view_order_status/', views.view_order_status, name='view_order_status'),
    path('update_order_status/<int:order_id>/', views.update_order_status, name='update_order_status'),
    path('search_order', views.search_order, name='search_order'),

    # Clear Order
    path('clear_order/<int:order_id>/', views.clear_order, name='clear_order'),
]

