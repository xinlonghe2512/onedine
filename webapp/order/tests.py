from django.contrib.auth.hashers import make_password
from django.test import TestCase, RequestFactory, override_settings
from django.urls import reverse
from users.models import User
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.messages.middleware import MessageMiddleware
from datetime import datetime
from reservation.models import ReservationLog, Reservation
from users.models import Role
from foodmenu.models import FoodMenu
from order.views import add_to_cart
from django.contrib.messages import get_messages


class addToCartTestCase(TestCase):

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
        
        self.userfailcase = User.objects.create(
            userEmailAddress='failcase@example.com',
            userFirstName='Fail',
            userLastName='Case',
            userHashedPassword = hashed_password,
            userPasswordSalt = password_salt,
            accountRoleId=Role.objects.get(pk=1),
            userPhoneNumber = "69696969"
        )
        
        self.staff = User.objects.create(
            userEmailAddress='staff@example.com',
            userFirstName='Staff',
            userLastName='User',
            userHashedPassword = hashed_password,
            userPasswordSalt = password_salt,
            accountRoleId=Role.objects.get(pk=2),
            userPhoneNumber = "96969696"
        )
        
        # Base case Data
        self.foodItem = FoodMenu.objects.create(
            foodItemName = "test food item",
            foodItemDescription = "testing unit test",
            foodItemAllergenInfo = "testing allergen info",
            foodItemCategory = "inshallah",
            foodItemCost = 10.00
        )
        
        self.reservation = Reservation.objects.create(
            reservationDateTime = datetime.now(),
            reservationStatus = "Checked In",
            numberOfGuest = 4,
            userId = self.user,
        )
        
        self.reservationLog = ReservationLog.objects.create(
            tableNumber = 1,
            reservationId = self.reservation,
            checkedInBy = self.staff,
        )
        
        #Failcase Data
        self.reservationFailCase = Reservation.objects.create(
            reservationDateTime = datetime.now(),
            reservationStatus = "Reserved",
            numberOfGuest = 4,
            userId = self.userfailcase,
        )
        
        self.reservationLogFailCase = ReservationLog.objects.create(
            tableNumber = 2,
            reservationId = self.reservationFailCase,
            checkedInBy = self.staff,
        )
        
        
        self.factory = RequestFactory()

    def add_session(self, user, request):
        # Simulate session middleware for logged-in user
        middleware = SessionMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        request.session['user_id'] = user.userId  # Simulate logged-in user
        request.session['reservation_id'] = self.reservation.reservationId
        request.session['user_role'] = self.user.accountRoleId.accountRoleName
        request.session.save()
        return request
    
    def add_session_without_reservation_id(self, user, request):
        # Simulate session middleware for logged-in user
        middleware = SessionMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        request.session['user_id'] = user.userId  # Simulate logged-in user
        request.session['user_role'] = self.user.accountRoleId.accountRoleName
        request.session.save()
        return request

    
    def enable_messages_middleware(self, request):
        # Enable message middleware for the request
        middleware = MessageMiddleware(get_response=lambda request: None)
        middleware.process_request(request)
        request.session.save()
        return request
    
    @override_settings(RATELIMIT_ENABLE=False)
    def test_base_addToCart(self):
        
        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data
        postData = {
            'quantity': 1
        }
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data =postData )
        
        # Add the user to the request and session
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, self.foodItem.foodItemId)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('order_menu'))

        # Check cart exist in cart
        self.assertIn('cart', request.session)
        
        # Check if item id is in the cart
        self.assertIn(self.foodItem.foodItemId, [item['foodItemId'] for item in request.session['cart']])
        
        # Check if the quantity is correct
        self.assertEqual(request.session['cart'][0]['quantity'], 1)
        
        # Check if messages are in the request
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Check if the message is correct
        message = messages[0]
        self.assertEqual(message.tags, 'success')  # Check message tags if necessary
        self.assertEqual(message.message, "Item added to cart.")  # Adjust based on your expected success message content
    
    @override_settings(RATELIMIT_ENABLE=False)  
    def test_negativeQuantity_addToCart(self):
        
        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data
        postData = {
            'quantity': -1
        }
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data =postData )
        
        # Add the user to the request and session
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, self.foodItem.foodItemId)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('order_menu'))
        
        # Check if messages are in the request
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Check if the message is correct
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, "Invalid quantity. Please enter a valid quantity.")  # Adjust based on your expected success message content
    
    @override_settings(RATELIMIT_ENABLE=False)   
    def test_quantityAboveMaxInt_addToCart(self):
        
        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data
        postData = {
            'quantity': 2147483648
        }
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data =postData )
        
        # Add the user to the request and session
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, self.foodItem.foodItemId)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('order_menu'))
        
        # Check if messages are in the request
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Check if the message is correct
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, "Invalid quantity. Please enter a valid quantity.")  # Adjust based on your expected success message content
    
    @override_settings(RATELIMIT_ENABLE=False)   
    def test_quantityNotIntType_addToCart(self):
        
        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data
        postData = {
            'quantity': 'Prof tram, i beg you, please give us an A for this assignment. We have been working so hard for this'
        }
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data =postData )
        
        # Add the user to the request and session
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, self.foodItem.foodItemId)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('order_menu'))
        
        # Check if messages are in the request
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Check if the message is correct
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, "Invalid quantity. Please enter a valid quantity.")  # Adjust based on your expected success message content
        
    @override_settings(RATELIMIT_ENABLE=False)   
    def test_fakeFoodItem_addToCart(self):
        
        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data
        postData = {
            'quantity': 1
        }
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data =postData )
        
        # Add the user to the request and session
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, 1000)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('order_menu'))
        
        # Check if messages are in the request
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Check if the message is correct
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, "Item does not exist.")  # Adjust based on your expected success message content
        
    @override_settings(RATELIMIT_ENABLE=False)
    def test_sqlInjection_addToCart(self):
        
        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data with SQL Injection
        postData = {
            'quantity': "' OR '1'='1"
        }
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data =postData )
        
        # Add the user to the request and session
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, self.foodItem.foodItemId)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('order_menu'))
        
        # Check if messages are in the request
        messages = list(get_messages(request))
        self.assertEqual(len(messages), 1)  # Adjust based on expected number of messages
        
        # Check if the message is correct
        message = messages[0]
        self.assertEqual(message.tags, 'error')  # Check message tags if necessary
        self.assertEqual(message.message, "Invalid quantity. Please enter a valid quantity.")  # Adjust based on your expected success message content
        
    @override_settings(RATELIMIT_ENABLE=False)    
    def test_reservationId_None_addToCart(self):

        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data with SQL Injection
        postData = {
            'quantity': 1
        }
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data =postData )
        
        # Add the user to the request and session
        request.user = self.user
        request = self.add_session_without_reservation_id(self.user,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, self.foodItem.foodItemId)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('index'))
        
    @override_settings(RATELIMIT_ENABLE=False)    
    def test_isNotCheckedIn_addToCart(self):

        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data with SQL Injection
        postData = {
            'quantity': 1
        }
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data =postData )
        
        # Add the user to the request and session
        request.user = self.userfailcase
        request = self.add_session(self.userfailcase,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, self.foodItem.foodItemId)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('index'))
        
    @override_settings(RATELIMIT_ENABLE=False)    
    def test_emptyCase_addToCart(self):
        
        # Create a URL for the view
        url = reverse('add_to_cart', args=[self.foodItem.foodItemId])
        
        # Create a POST data
       
        
        # Create a POST request with the Post data
        request = self.factory.post(url, data = {} )
        
        # Add the user to the request and session
        request.user = self.user
        request = self.add_session(self.user,request)
        request = self.enable_messages_middleware(request)
        
        # add the cart to the session with the food item
        response = add_to_cart(request, self.foodItem.foodItemId)
        
        # Check if the response is a redirect
        self.assertEqual(response.status_code, 302)
        
        # Check if the response is redirecting to the correct page
        self.assertEqual(response.url, reverse('order_menu'))

        