from django.contrib.auth.hashers import make_password
from django.test import TestCase, RequestFactory, override_settings
from django.urls import reverse
from users.models import User
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.messages.middleware import MessageMiddleware
from .models import Reservation
from .forms import ReservationForm
from users.models import Role
from .views import create_reservation
from django.contrib.messages import get_messages

class ReservationTestCase(TestCase):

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
        password_salt = 'test_salt_12345678901234567890123456789012'
        if len(password_salt) > 32:
            password_salt = password_salt[:32]
        hashed_password = make_password('password', salt=password_salt)
        if len(hashed_password) > 72:
            hashed_password = hashed_password[:72]
        
        self.user = User.objects.create(
            userEmailAddress='regular@example.com',
            userFirstName='Regular',
            userLastName='User',
            userHashedPassword = hashed_password,
            userPasswordSalt = password_salt,
            accountRoleId=Role.objects.get(pk=1),
            userPhoneNumber = "89898989"
        )
        self.staff = User.objects.create(
            userEmailAddress='staff@example.com',
            userFirstName='Staff',
            userLastName='User',
            userHashedPassword = hashed_password,
            userPasswordSalt = password_salt,
            accountRoleId=Role.objects.get(pk=2),
            userPhoneNumber = "69696969"
        )
        

        self.factory = RequestFactory()

    def add_session(self, user, request):
        # Simulate session middleware for logged-in user
        middleware = SessionMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        request.session['user_id'] = user.userId  # Simulate logged-in user
        request.session.save()
        return request
    
    def enable_messages_middleware(self, request):
        # Enable message middleware for the request
        middleware = MessageMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        return request
    
    
    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "4",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        self.assertTrue(form.is_valid())
        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertTrue(Reservation.objects.filter(userId=self.user).exists())


    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_existing(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate":  "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        self.assertTrue(form.is_valid())
        response = create_reservation(request)
        response = create_reservation(request)
        messages = list(get_messages(request))
        message = messages[-1]
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertEqual(message.message, 'You already have a reservation at this date .')
    
    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated_emptyguest(self):
        
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        
        self.assertFalse(form.is_valid())
        

        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.user).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated_negaGuest(self):
        
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "-1",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        
        self.assertFalse(form.is_valid())
        

        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.user).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated_floatGuest(self):
        
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "0.5",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        
        self.assertFalse(form.is_valid())
        

        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.user).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated_moreGuest(self):
        
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "6",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        
        self.assertFalse(form.is_valid())
        

        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.user).exists())

        
    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated_emptydate(self):
        
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        
        self.assertFalse(form.is_valid())
        

        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.user).exists())
    
    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated_emptytime(self):
        
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "2024-08-31",
            "reservationTime": ""
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        
        self.assertFalse(form.is_valid())
        

        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.user).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated_pastdate(self):
        
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "2023-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        
        self.assertFalse(form.is_valid())
        

        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.user).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_authenticated_not30minutetime(self):
        
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:45"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        form = ReservationForm(request.POST, user=self.user)  # Pass user=self.user to the form
        
        self.assertFalse(form.is_valid())
        

        response = create_reservation(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.user).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_create_reservation_non_authenticated(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data =postData )
        request.user = self.staff
        request = self.add_session(self.staff,request)
        request = self.enable_messages_middleware(request)
        
        form = ReservationForm(request.POST, user=self.staff)  # Pass user=self.user to the form
        self.assertTrue(form.is_valid())
        response = create_reservation(request)
        # Check if the response redirects to the login page
        self.assertEqual(response.status_code, 302)
        
        
        # Check if no reservation was created
        self.assertFalse(Reservation.objects.filter(userId=self.staff).exists())
        self.assertEqual(response.url, reverse('index'))

    @override_settings(RATELIMIT_ENABLE=False)
    def test_xss_injection_numberofGuests(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "<script>alert('XSS');</script>",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data=postData)
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)

        response = create_reservation(request)
        self.assertFalse(form.is_valid())
        # Check if the response redirects to the reservation page
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.staff).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_xss_injection_reservationDate(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "<script>alert('XSS');</script>",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data=postData)
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)

        response = create_reservation(request)
        self.assertFalse(form.is_valid())
        # Check if the response redirects to the reservation page
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.staff).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_xss_injection_reservationTime(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "2024-08-31",
            "reservationTime": "<script>alert('XSS');</script>"
        }
        request = self.factory.post(url, data=postData)
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)

        response = create_reservation(request)
        self.assertFalse(form.is_valid())
        # Check if the response redirects to the reservation page
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.staff).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_sql_injection_numberofGuests(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2; DROP TABLE users;",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data=postData)
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)

        response = create_reservation(request)
        self.assertFalse(form.is_valid())
        # Check if the response redirects to the reservation page
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.staff).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_sql_injection_reservationDate(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "2024-08-31;</script>; DROP TABLE users;",
            "reservationTime": "14:30"
        }
        request = self.factory.post(url, data=postData)
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)

        response = create_reservation(request)
        self.assertFalse(form.is_valid())
        # Check if the response redirects to the reservation page
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.staff).exists())

    @override_settings(RATELIMIT_ENABLE=False)
    def test_sql_injection_reservationTime(self):
        url = reverse('create_reservation')
        postData = {
            "numberOfGuest": "2",
            "reservationDate": "2024-08-31",
            "reservationTime": "14:30; DROP TABLE users;"
        }
        request = self.factory.post(url, data=postData)
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        form = ReservationForm(request.POST, user=self.user)

        response = create_reservation(request)
        self.assertFalse(form.is_valid())
        # Check if the response redirects to the reservation page
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('reservation'))
        self.assertFalse(Reservation.objects.filter(userId=self.staff).exists())
