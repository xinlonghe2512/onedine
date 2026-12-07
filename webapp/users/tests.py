from django.contrib.auth.hashers import make_password
from django.test import TestCase, RequestFactory, override_settings
from django.urls import reverse
from users.models import User
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.messages import get_messages

from users.models import Role
from .views import *

from django.contrib.auth.hashers import make_password
from django.test import TestCase, RequestFactory, override_settings
from django.urls import reverse
from users.models import User
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.messages import get_messages
import time
from users.models import Role, UserTOTP
from users.views import *
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.conf import settings
from selenium.webdriver.chrome.service import Service
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
import datetime
from selenium.webdriver.firefox.service import Service as FirefoxService


class registerTestCase(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        Role.objects.get_or_create(
             accountRoleId = 1,
            accountRoleName = "Customer"
        )
        Role.objects.get_or_create(
             accountRoleId = 2,
            accountRoleName = "Service Staff"
        )
        Role.objects.get_or_create(
             accountRoleId = 3,
            accountRoleName = "Administrator"
        )

    #This is needed for middleware reasons not very sure
    def enable_messages_middleware(self, request):
        # Enable message middleware for the request
        middleware = MessageMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        return request
    
    def add_session(self, request):
        # Simulate session middleware for logged-in user
        middleware = SessionMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        #request.session['user_id'] = user.userId  # Simulate logged-in user
        request.session.save()
        return request
    
    # Base Case
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_customer_correct(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'success')  # Check message tags if necessary
        self.assertEqual(message.message, 'A link to activate your account has been emailed to the address provided.')  # Adjust based on your expected success message content

    # If any fields are empty (test on phone field)
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_empty_field(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'All fields are required.')  # Adjust based on your expected success message content

    # First Name field longer than 50 characters
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_firstname_51char(self):
        url = reverse('register')
        postData = {
            "first_name": "a" * 51,
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'First name cannot exceed 50 characters.')  # Adjust based on your expected success message content

    # Last Name field longer than 50 characters
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_lastname_51char(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "a" * 51,
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Last name cannot exceed 50 characters.')  # Adjust based on your expected success message content

    # Email field longer than 100 characters
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_email_101char(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "a" * 89 + "@example.com",
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Email cannot exceed 100 characters.')  # Adjust based on your expected success message content

    # Email field invalid format
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_email_invalid(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "a" * 30,
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Invalid email address.')  # Adjust based on your expected success message content

    # Phone field invalid SG format
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_phone_invalid(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "11111111",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Please enter a valid 8-digit Singapore phone number starting with 8 or 9.')  # Adjust based on your expected success message content

    # Password field shorter than 8 characters
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_password_7char(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "a" * 7,
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Password must be at least 8 characters long.')  # Adjust based on your expected success message content

    # Password and Confirm Password field does not match
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_passwords_nomatch(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357915"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Passwords do not match.')  # Adjust based on your expected success message content

    # Password field using common passwords
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_password_common(self):
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "12345678",
            "confirm_password": "12345678"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Password is too common. Please choose a stronger password.')  # Adjust based on your expected success message content

    # User Email already exists in database
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_email_exist(self):
        salt = os.urandom(16).hex()
        hashed_password = hashlib.pbkdf2_hmac('sha256', "dragon1357911".encode('utf-8'), salt.encode('utf-8'), 100000).hex()
        self.user = User.objects.create(
            userEmailAddress='regular@example.com',
            userFirstName='Regular',
            userLastName='User',
            userHashedPassword = hashed_password,
            userPasswordSalt = salt,
            accountRoleId=Role.objects.get(pk=1),
            userPhoneNumber = "88888888",
            isVerified = True
        )
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'success')  # Check message tags if necessary
        self.assertEqual(message.message, 'A link to activate your account has been emailed to the address provided.')  # Adjust based on your expected success message content

    # Phone already exists in database
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_phone_exist(self):
        salt = os.urandom(16).hex()
        hashed_password = hashlib.pbkdf2_hmac('sha256', "dragon1357911".encode('utf-8'), salt.encode('utf-8'), 100000).hex()
        self.user = User.objects.create(
        userEmailAddress='notregular@example.com',
        userFirstName='Regular',
        userLastName='User',
        userHashedPassword = hashed_password,
        userPasswordSalt = salt,
        accountRoleId=Role.objects.get(pk=1),
        userPhoneNumber = "98765432",
        isVerified = True
        )
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Phone number already in use.')  # Adjust based on your expected success message content

    # Customer role does not exist
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_customer_notexist(self):
        Role.objects.filter(accountRoleId=1).delete()
        url = reverse('register')
        postData = {
            "first_name": "farhan",
            "last_name": "ismail",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "dragon1357911",
            "confirm_password": "dragon1357911"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, 'Customer role does not exist.')  # Adjust based on your expected success message content

    # SQL injection on firstname, lastname, password and confirm password
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_sqli(self):
        url = reverse('register')
        postData = {
            "first_name": "' OR 1=1;--",
            "last_name": "' OR 1=1;--",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "' OR 1=1;--",
            "confirm_password": "' OR 1=1;--"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'success')  # Check message tags if necessary
        self.assertEqual(message.message, 'A link to activate your account has been emailed to the address provided.')  # Adjust based on your expected success message content

    # XSS on firstname, lastname, password and confirm password
    @override_settings(RATELIMIT_ENABLE=False)
    def test_register_xss(self):
        url = reverse('register')
        postData = {
            "first_name": "<script>alert('');</script>",
            "last_name": "<script>alert('');</script>",
            "email": "regular@example.com",
            "phone": "98765432",
            "password": "<script>alert('');</script>",
            "confirm_password": "<script>alert('');</script>"
        }
        request = self.factory.post(url, data =postData )
        request = self.add_session(request)
        request = self.enable_messages_middleware(request)
        response = register_view(request)
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Example assertion for message content
        message = messages[0]
        self.assertEqual(message.tags, 'success')  # Check message tags if necessary
        self.assertEqual(message.message, 'A link to activate your account has been emailed to the address provided.')  # Adjust based on your expected success message content
        
        
class loginTestCase(TestCase):
    def setUp(self):
        Role.objects.get_or_create(
             accountRoleId = 1,
            accountRoleName = "Customer"
        )
        Role.objects.get_or_create(
             accountRoleId = 2,
            accountRoleName = "Service Staff"
        )
        Role.objects.get_or_create(
             accountRoleId = 3,
            accountRoleName = "Administrator"
        )
         # Generate password salt and hash the password
        salt = os.urandom(16).hex()
        hashed_password = hashlib.pbkdf2_hmac('sha256', "password".encode('utf-8'), salt.encode('utf-8'), 100000).hex()
        
        self.user = User.objects.create(
            userEmailAddress='regular@example.com',
            userFirstName='Regular',
            userLastName='User',
            userHashedPassword = hashed_password,
            userPasswordSalt = salt,
            accountRoleId=Role.objects.get(pk=1),
            userPhoneNumber = "69696969",
            isVerified = True
        )
        
        self.factory = RequestFactory()

    #This is needed for middleware reasons not very sure
    def enable_messages_middleware(self, request):
        # Enable message middleware for the request
        middleware = MessageMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        return request
    
    def add_session(self, user, request):
        # Simulate session middleware for logged-in user
        middleware = SessionMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        #request.session['user_id'] = user.userId  # Simulate logged-in user
        request.session.save()
        return request
    
    @override_settings(RATELIMIT_ENABLE=False)
    def test_login_customer_correct(self):
            url = reverse('login')
            postData = {
                "email": "regular@example.com",
                "password": "password"
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)
            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'success')  # Check message tags if necessary
            self.assertEqual(message.message, 'OTP has been sent to your email.')  # Adjust based on your expected success message content

    @override_settings(RATELIMIT_ENABLE=False)
    def test_empty_password(self):
            url = reverse('login')
            postData = {
                "email": "regular@example.com",
                "password": ""
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)
            
            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'error')  # Check message tags if necessary
            self.assertEqual(message.message, 'Login failed; Invalid email or password.')  # Adjust based on your expected success message content
    
    @override_settings(RATELIMIT_ENABLE=False)
    def test_empty_email(self):
            url = reverse('login')
            postData = {
                "email": "",
                "password": "password"
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)
            
            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'error')  # Check message tags if necessary
            self.assertEqual(message.message, 'Login failed; Invalid email or password.')  # Adjust based on your expected success message content
    
    @override_settings(RATELIMIT_ENABLE=False)
    def test_wrong_email(self):
            url = reverse('login')
            postData = {
                "email": "wrongemail@example.com",
                "password": "password"
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)
            
            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'error')  # Check message tags if necessary
            self.assertEqual(message.message, 'Login failed; Invalid email or password.')  # Adjust based on your expected success message content
   
    @override_settings(RATELIMIT_ENABLE=False)
    def test_wrong_password(self):
            url = reverse('login')
            postData = {
                "email": "regular@example.com",
                "password": "wrongpassword"
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)
            
            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'error')  # Check message tags if necessary
            self.assertEqual(message.message, 'Login failed; Invalid email or password.')  # Adjust based on your expected success message content
    
    @override_settings(RATELIMIT_ENABLE=False)        
    def test_account_lockout(self):
                url = reverse('login')
                postData = {
                    "email": "regular@example.com",
                    "password": "wrongpassword"
                }
                request = self.factory.post(url, data =postData)
                request.user = self.user
                request = self.add_session(self.user,request)
                request = self.enable_messages_middleware(request)
                response = login_view(request)
                response = login_view(request)
                response = login_view(request)
                response = login_view(request) 
 
                correct_data = {
                    "email": "regular@example.com",
                    "password": "password"
                }
                
                request = self.factory.post(url, data =correct_data)
                request = self.add_session(self.user,request)
                request = self.enable_messages_middleware(request)
                response = login_view(request)
                messages = list(get_messages(request))
                
                # Example assertion for message content
                message = messages[-1]
                self.assertEqual(message.tags, 'error')  # Check message tags if necessary
                self.assertEqual(message.message, 'You have been currently timed out due to too many failed login attempts. Please try again in 15 minutes.')  # Adjust based on your expected success message content
    
    @override_settings(RATELIMIT_ENABLE=False)
    def test_xss_email(self):
            url = reverse('login')
            postData = {
                "email": "<script>alert('XSS');</script>",
                "password": "password"
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)

            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'error')  # Check message tags if necessary
            self.assertEqual(message.message, 'Login failed; Invalid email or password.')  # Adjust based on your expected success message content
    
    @override_settings(RATELIMIT_ENABLE=False)        
    def test_xss_password(self):
            url = reverse('login')
            postData = {
                "email": "regular@example.com",
                "password": "<script>alert('XSS');</script>"
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)
            
            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'error')  # Check message tags if necessary
            self.assertEqual(message.message, 'Login failed; Invalid email or password.')  # Adjust based on your expected success message content

    # Test login for customer
    @override_settings(RATELIMIT_ENABLE=False)
    def test_sqli_email(self):
            url = reverse('login')
            postData = {
                "email": "' OR '1'='1",
                "password": "password"
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)
            
            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'error')  # Check message tags if necessary
            self.assertEqual(message.message, 'Login failed; Invalid email or password.')  # Adjust based on your expected success message content

    @override_settings(RATELIMIT_ENABLE=False)
    def test_sqli_password(self):
            url = reverse('login')
            postData = {
                "email": "regular@example.com",
                "password": "' OR '1'='1"
            }
            request = self.factory.post(url, data =postData )
            request.user = self.user
            request = self.add_session(self.user,request)
            request = self.enable_messages_middleware(request)
            response = login_view(request)
            messages = list(get_messages(request))
            self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
            
            # Example assertion for message content
            message = messages[0]
            self.assertEqual(message.tags, 'error')  # Check message tags if necessary
            self.assertEqual(message.message, 'Login failed; Invalid email or password.')  # Adjust based on your expected success message content

from django.contrib.sessions.backends.db import SessionStore
class SeleniumTestCase(StaticLiveServerTestCase):
    host = 'web'
    port = 8000
    
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        options = webdriver.ChromeOptions()
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument("--disable-gpu")
        session = SessionStore()
        session['key'] = 'value'
        session.create()
        cls.session_key = session.session_key
        Role.objects.get_or_create(
             accountRoleId = 1,
            accountRoleName = "Customer"
        )
        Role.objects.get_or_create(
             accountRoleId = 2,
            accountRoleName = "Service Staff"
        )
        # Set up the WebDriver to use the remote Selenium server
        cls.driver = None
        try:
            cls.driver = webdriver.Remote(
                command_executor='http://chrome:4444/wd/hub',
                options=options
            )
            print("Successfully connected to Selenium server.")
        except Exception as e:
            print(f"Failed to connect to Selenium server: {e}")

    @classmethod
    def tearDownClass(cls):
        if cls.driver:
            cls.driver.quit()
        super().tearDownClass()

@override_settings(MIDDLEWARE = [
    'csp.middleware.CSPMiddleware',
    'django.middleware.gzip.GZipMiddleware',
    'django.middleware.security.SecurityMiddleware',
    "django_permissions_policy.PermissionsPolicyMiddleware",
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
)
class AuthenticationFormTest(SeleniumTestCase):
    def test_authentication_form(self):
        print("Now Starting UI Test for Register and Login")
        # Step 1: Register User
        self.driver.get('http://web:8000/register/')
        print("Arrived at Register Page...")

        # Fill out the registration form
        first_name = self.driver.find_element(By.NAME, 'first_name')
        last_name = self.driver.find_element(By.NAME, 'last_name')
        email = self.driver.find_element(By.NAME, 'email')
        phone = self.driver.find_element(By.NAME, 'phone')
        password = self.driver.find_element(By.NAME, 'password')
        confirm_password = self.driver.find_element(By.NAME, 'confirm_password')

        first_name.send_keys('John')
        last_name.send_keys('Smite')
        email.send_keys('bivorih642@joeroc.com')
        phone.send_keys('85431212')
        password.send_keys('ThisisaVEryStr0ngPassword!')
        confirm_password.send_keys('ThisisaVEryStr0ngPassword!')
        
        self.assertEqual(first_name.get_attribute('value'), "John")
        self.assertEqual(last_name.get_attribute('value'), "Smite")
        self.assertEqual(email.get_attribute('value'), 'bivorih642@joeroc.com')
        self.assertEqual(phone.get_attribute('value'), "85431212")
        self.assertEqual(password.get_attribute('value'), "ThisisaVEryStr0ngPassword!")
        self.assertEqual(confirm_password.get_attribute('value'), "ThisisaVEryStr0ngPassword!")
        print("Registration Form Filled Up Successfully...")
        # Submit the registration form
        submit_button = self.driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        
        submit_button.click()
        print("Register Button clicked...")
        # Step 2: Enter OTP for registration
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.NAME, 'otp'))
        )
        print("Arrived at OTP Page...")
        otp_input = self.driver.find_element(By.NAME, 'otp')
        userotpi = (UserTOTP.objects.filter(userId__userEmailAddress='bivorih642@joeroc.com').values_list('tOtp', flat=True).first())
        userotp = f"{userotpi:06d}"
        print("Received OTP email...")
        otp_input.send_keys(userotp)  # Use the fake OTP value
        self.assertEqual(otp_input.get_attribute('value'), str(userotp))
        print("OTP Field filled up successfully...")

        # Submit the OTP form
        otp_submit_button = self.driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        
        otp_submit_button.click()
        print("OTP submitted...")
        
        # Step 3: Verify OTP submission success
        WebDriverWait(self.driver, 10).until(
            EC.url_contains('login')
        )
        print("OTP Verification Successful...")

        # Step 4: Log in with the registered user
        self.driver.get('http://web:8000/login/')
        print("Arrived at Login Page...")

        login_email = self.driver.find_element(By.NAME, 'email')
        login_password = self.driver.find_element(By.NAME, 'password')
        
        login_email.send_keys('bivorih642@joeroc.com')
        login_password.send_keys('ThisisaVEryStr0ngPassword!')
        print("Email and Password have been entered...")
        self.assertEqual(login_email.get_attribute('value'), "bivorih642@joeroc.com")
        self.assertEqual(login_password.get_attribute('value'), "ThisisaVEryStr0ngPassword!")
        print("Login Form Filled Successfully...")

        # Submit the login form
        login_submit_button = self.driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        login_submit_button.click()
        print("Login Button Clicked...")
        # Step 5: Enter OTP for login
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.NAME, 'otp'))
        )
        otp_input = self.driver.find_element(By.NAME, 'otp')
        loginOTPi = UserTOTP.objects.filter(userId__userEmailAddress='bivorih642@joeroc.com').values_list('tOtp', flat=True).first()
        loginOTP = f"{loginOTPi:06d}"
        print("Received OTP email")
        otp_input.send_keys(loginOTP)  # Use the fake OTP value for login
        self.assertEqual(otp_input.get_attribute('value'), str(loginOTP))
        print("OTP Field filled up successfully...")

        # Submit the OTP form for login
        otp_submit_button = self.driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        self.assertEqual(otp_input.get_attribute('value'), str(loginOTP))
        otp_submit_button.click()
        print("OTP submitted...")
        self.assertIn("hustle and bustle",self.driver.page_source)
        print("OTP Verification Success..")
        print("Arrived at index Page...")        

        

