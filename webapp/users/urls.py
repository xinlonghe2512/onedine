from django.urls import path
from .views import *

urlpatterns = [
    path('', index, name='index'),
    
    path('menu/', menu, name='menu'),
    path('login/', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('logout/', logout_view, name='logout'),
    path('profile/', profile_view, name='profile'),
    path('update_password/', update_password_view, name='update_password'),
    path('update_password_otp/', update_password_otp_view, name='update_password_otp'),
    path('update_details/', update_details_view, name='update_details'),
    path('otp/', otp_view, name='otp'),
    path('complete_login/', complete_login_view, name='complete_login'),
    path('complete_registration/', complete_registration_view, name='complete_registration'),
    path('reset_password_request/', reset_password_request_view, name='reset_password_request'),
    path('reset_password/', reset_password_view, name='reset_password'),
    path('adminConsole/', adminConsole, name='adminConsole'),
    path('delete_account/', delete_account, name='delete_account'),
    path('reset_accountpw/<str:userEmailAddress>/', reset_accountpw, name='reset_accountpw'),
    path('accountCreate/', accountCreate, name='accountCreate'),
    path('adminVerification/', adminVerification, name='adminVerification'),
    path('error/', error, name='error'),
]