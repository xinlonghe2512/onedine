from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib import messages
from .models import User, UserLogs, Role, UserTOTP
from django.contrib.auth.hashers import make_password
import hashlib
import os
import re
from django.utils import timezone
from django.utils.html import escape
from datetime import timedelta
from django_recaptcha.fields import ReCaptchaField
from django_recaptcha.widgets import ReCaptchaV2Checkbox
import requests
from django.conf import settings
import random
from django.urls import reverse
import string
from django.core.mail import send_mail
from django_ratelimit.decorators import ratelimit
import time
from foodmenu.models import FoodMenu
import base64
from reservation.models import Reservation
from django.contrib.sessions.models import Session
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
import smtplib

def sanitize_input(input_str):
    return escape(input_str.strip())

def check_reservations(request):
    
    # Get the single checked-in reservation for the user
    reservation_exists = Reservation.objects.filter(reservationStatus='Checked In', userId=request.session['user_id']).exists()
    
    if reservation_exists:
        return True
    else:
        return False
        
def index(request):
    try:
        if 'user_id' in request.session:
        
            try:
                # Get the currently logged-in user
                user = User.objects.get(pk=request.session['user_id'])
                
            except User.DoesNotExist:
                # Handle the case where the user is not found
                del request.session['user_id']
                del request.session['user_email']
                del request.session['user_role']
                return redirect('login')
        
        food_items = FoodMenu.objects.all()  # Retrieve all food items from the database
        for item in food_items:
            if item.foodItemImage:
                base64_encoded = base64.b64encode(item.foodItemImage)
                
                # Decode bytes to UTF-8 string (for displaying or storing)
                item.base64_string = base64_encoded.decode('utf-8')
            else:
                item.base64_string = None  # Handle case where image is not present or empty
                
        if 'user_id' in request.session:
            is_checked_in = check_reservations(request)
            if is_checked_in:
                 # Get the single checked-in reservation for the user
                reservation = get_object_or_404(Reservation, reservationStatus='Checked In', userId=request.session['user_id'])
                # add reservation_id to the session
                request.session['reservation_id'] = reservation.reservationId
                return render(request, 'index.html', {'food_items': food_items, 'is_checked_in': is_checked_in})
            else:
                return render(request, 'index.html', {'food_items': food_items})
        else:
            return render(request, 'index.html', {'food_items': food_items})
        
    except:
        return redirect('error')


def menu(request):
    return render(request, 'menu.html')

def error(request):
    return render(request, 'error_handling.html')

@ratelimit(key='ip', rate='10/m', block=True)
def login_view(request):
    
    try:
        if 'user_id' in request.session:
            return redirect('index')  # Redirect to index if user is already logged in

        if request.method == 'POST':
            email = sanitize_input(request.POST['email'])
            password = sanitize_input(request.POST['password'])

            # reCAPTCHA validation
            recaptcha_response = request.POST.get('g-recaptcha-response')
            data = {
                'secret': settings.RECAPTCHA_PRIVATE_KEY,
                'response': recaptcha_response
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()

            if result['success']:  # If reCAPTCHA test passed
                try:
                    user = User.objects.get(userEmailAddress=email)
                    if not user.isVerified:
                        messages.error(request, "Your account is not verified. Please check your email for the verification link.")
                        return redirect('login')

                    salt = user.userPasswordSalt
                    hashed_password = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

                    # Check for account lockout
                    if user.userFailedLoginCount > 3 and timezone.now() - user.lastLoginAttemptTimestamp < timedelta(minutes=15):
                        messages.error(request, "You have been currently timed out due to too many failed login attempts. Please try again in 15 minutes.")
                        user_log = UserLogs(
                            userStatus="Account locked due to too many failed attempts",
                            userId=user
                        )
                        user_log.save()
                        return redirect('login')

                    if hashed_password == user.userHashedPassword:
                        
                        # Clear expired OTPs
                        UserTOTP.objects.filter(tOtpCreationTimestamp__lt=timezone.now() - timedelta(minutes=15)).delete()

                        # Generate and send OTP
                        otp = ''.join(random.choices(string.digits, k=6))
                        
                        # Check for existing OTP
                        try:
                            otp_record = UserTOTP.objects.get(userId=user)
                            otp_record.tOtp = otp
                            otp_record.tOtpCreationTimestamp = timezone.now()
                            otp_record.save()
                        except UserTOTP.DoesNotExist:
                            UserTOTP.objects.create(userId=user, tOtp=otp, tOtpCreationTimestamp=timezone.now())

                        try:
                            send_mail(
                            'Your OTP Code',
                            f'Your OTP code is {otp}',
                            'from@example.com',
                            [email],
                            fail_silently=False,
                            )

                            # Log OTP request for login
                            user_log = UserLogs(
                                userStatus="OTP requested for login",
                                userId=user
                            )
                            user_log.save()

                            messages.success(request, 'OTP has been sent to your email.')
                            return render(request, 'otp.html', {'action': 'login', 'email': email})
                        except (smtplib.SMTPException, Exception) as e:
                            messages.error(request, "Something unexpected happened. Please try again later.")
                            return redirect('login')
                    else:
                        user.userFailedLoginCount += 1  # Increment failed login count
                        user.lastLoginAttemptTimestamp = timezone.now()
                        user.save()

                        # Log the failed login attempt
                        user_log = UserLogs(
                            userStatus="Login password fail",
                            userId=user
                        )
                        user_log.save()

                        messages.error(request, "Login failed; Invalid email or password.")
                except User.DoesNotExist:
                    messages.error(request, "Login failed; Invalid email or password.")
            else:
                messages.error(request, "Invalid reCAPTCHA. Please try again.")

        return render(request, 'login.html', {'recaptcha_public_key': settings.RECAPTCHA_PUBLIC_KEY})
    
    except:
        return redirect('error')


@ratelimit(key='ip', rate='10/m', block=True)
def register_view(request):
    try:
        if 'user_id' in request.session:
            return redirect('index')  # Redirect to index if user is already logged in
        otp_pre_fill = request.GET.get('otp', '')  # Get OTP from URL parameters if available

        if request.method == 'POST':
            # reCAPTCHA validation
            recaptcha_response = request.POST.get('g-recaptcha-response')
            data = {
                'secret': settings.RECAPTCHA_PRIVATE_KEY,
                'response': recaptcha_response
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()

            if result['success']:  # If reCAPTCHA test passed
                first_name = sanitize_input(request.POST['first_name'])
                last_name = sanitize_input(request.POST['last_name'])
                email = sanitize_input(request.POST['email'])
                phone = sanitize_input(request.POST['phone'])
                password = sanitize_input(request.POST['password'])
                confirm_password = sanitize_input(request.POST['confirm_password'])

                # Basic validation
                if not first_name or not last_name or not email or not phone or not password or not confirm_password:
                    messages.error(request, "All fields are required.")
                    return redirect('register')

                # Validate first name
                if len(first_name) > 50:
                    messages.error(request, "First name cannot exceed 50 characters.")
                    return redirect('register')

                # Validate last name
                if len(last_name) > 50:
                    messages.error(request, "Last name cannot exceed 50 characters.")
                    return redirect('register')

                # Validate email
                if len(email) > 100:
                    messages.error(request, "Email cannot exceed 100 characters.")
                    return redirect('register')
                if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
                    messages.error(request, "Invalid email address.")
                    return redirect('register')

                # Validate phone number
                if not re.match(r'^[89]\d{7}$', phone):
                    messages.error(request, "Please enter a valid 8-digit Singapore phone number starting with 8 or 9.")
                    return redirect('register')

                # Validate password
                if not re.match(r'^.{8,}$', password):
                    messages.error(request, "Password must be at least 8 characters long.")
                    return redirect('register')

                # Validate password match
                if password != confirm_password:
                    messages.error(request, "Passwords do not match.")
                    return redirect('register')

                # Check password against common passwords
                try:
                    validate_password(password)
                except ValidationError as e:
                    messages.error(request, "Password is too common. Please choose a stronger password.")
                    return redirect('register')

                # Check for existing user
                if User.objects.filter(userEmailAddress=email).exists():
                    messages.success(request, "A link to activate your account has been emailed to the address provided.")
                    return redirect('login')

                # Check for existing phone number
                if User.objects.filter(userPhoneNumber=phone).exists():
                    messages.error(request, "Phone number already in use.")
                    return redirect('register')

                try:
                    # Generate password salt and hash the password
                    salt = os.urandom(16).hex()
                    hashed_password = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

                    # Fetch the "Customer" role
                    try:
                        customer_role = Role.objects.get(accountRoleId=1)
                    except Role.DoesNotExist:
                        messages.error(request, "Customer role does not exist.")
                        return redirect('register')

                    # Prepare the user data but do not save it yet
                    user = User(
                        userFirstName=first_name,
                        userLastName=last_name,
                        userHashedPassword=hashed_password,
                        userPasswordSalt=salt,
                        userPhoneNumber=phone,
                        userEmailAddress=email,
                        userCreationTimestamp=timezone.now(),
                        accountRoleId=customer_role,
                        isVerified=False  # User is not verified by default
                    )

                    # Generate OTP
                    otp = ''.join(random.choices(string.digits, k=6))

                    # Generate email verification link with OTP
                    verification_url = request.build_absolute_uri(reverse('otp') + f'?otp={otp}&email={email}&action=register')

                    # Send email
                    send_mail(
                        'Your OTP Code',
                        f'Your OTP code is {otp}\n\nYou can verify your email by clicking the following link: {verification_url}',
                        'from@example.com',
                        [email],
                        fail_silently=False,
                    )

                    # Save the user only if the email was sent successfully
                    user.save()

                    # Clear expired OTPs
                    UserTOTP.objects.filter(tOtpCreationTimestamp__lt=timezone.now() - timedelta(minutes=15)).delete()

                    # Check for existing OTP
                    try:
                        otp_record = UserTOTP.objects.get(userId=user)
                        otp_record.tOtp = otp
                        otp_record.tOtpCreationTimestamp = timezone.now()
                        otp_record.save()
                    except UserTOTP.DoesNotExist:
                        UserTOTP.objects.create(userId=user, tOtp=otp, tOtpCreationTimestamp=timezone.now())

                    # Log OTP request for registration
                    user_log = UserLogs(
                        userStatus="OTP requested for registration",
                        userId=user
                    )
                    user_log.save()

                    messages.success(request, "A link to activate your account has been emailed to the address provided.")
                    return render(request, 'otp.html', {'action': 'register', 'email': email})

                except (smtplib.SMTPException, Exception) as e:
                    messages.error(request, "Something unexpected happened. Please try again later.")
                    return redirect('register')

            else:
                messages.error(request, "Invalid reCAPTCHA. Please try again.")
            
        return render(request, 'register.html', {'recaptcha_public_key': settings.RECAPTCHA_PUBLIC_KEY, 'otp': otp_pre_fill})
    
    except:
        return redirect('error')


@ratelimit(key='ip', rate='10/m', block=True)
def logout_view(request):
    
    try:
        if 'user_id' in request.session:
            try:
                user = User.objects.get(pk=request.session['user_id'])
                # Log the account logging out in UserLogs
                user_log = UserLogs(
                    userStatus="User has logged out",
                    userId=user
                )
                user_log.save()
            except User.DoesNotExist:
                pass

            # Clear the session
            del request.session['user_id']
            del request.session['user_email']
            del request.session['user_role']
            
            messages.success(request, "You have been logged out.")
            
        return redirect('login')
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def profile_view(request):
    
    try:
        if 'user_id' not in request.session:
            return redirect('login')

        try:
            user = User.objects.get(pk=request.session['user_id'])
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect('login')

        context = {
            'first_name': user.userFirstName,
            'last_name': user.userLastName,
            'email': user.userEmailAddress,
            'phone': user.userPhoneNumber,
            'creation_date': user.userCreationTimestamp.date()
        }

        return render(request, 'profile.html', context)
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def update_password_view(request):
    
    try:
        if 'user_id' not in request.session:
            return redirect('login')

        if request.method == 'POST':
            current_password = sanitize_input(request.POST['current_password'])
            new_password = sanitize_input(request.POST['new_password'])
            confirm_new_password = sanitize_input(request.POST['confirm_new_password'])
            user = User.objects.get(pk=request.session['user_id'])

            # Validate password
            if not re.match(r'^.{8,}$', new_password):
                messages.error(request, "Password must be at least 8 characters long.")
                return redirect('update_password')
            
            # Validate password
            if not re.match(r'^.{8,}$', current_password):
                messages.error(request, "Password must be at least 8 characters long.")
                return redirect('update_password')
            
            # Check password against common passwords
            try:
                validate_password(current_password)
            except ValidationError as e:
                messages.error(request, "Password is too common. Please choose a stronger password.")
                return redirect('update_password')

            if new_password != confirm_new_password:
                user_log = UserLogs(
                    userStatus="Account could not match their password",
                    userId=user
                )
                user_log.save()
                messages.error(request, "New passwords do not match.")
                return redirect('update_password')

            try:
                salt = user.userPasswordSalt
                hashed_current_password = hashlib.pbkdf2_hmac('sha256', current_password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

                if hashed_current_password != user.userHashedPassword:
                    user_log = UserLogs(
                        userStatus="Account has key wrong current password",
                        userId=user
                    )
                    user_log.save()
                    messages.error(request, "Current password is incorrect.")
                    return redirect('update_password')

                hashed_new_password_current_salt = hashlib.pbkdf2_hmac('sha256', new_password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

                if hashed_new_password_current_salt == user.userHashedPassword:
                    user_log = UserLogs(
                        userStatus="Account tried to reuse current password",
                        userId=user
                    )
                    user_log.save()
                    messages.error(request, "New password must be different from the current password.")
                    return redirect('update_password')

                if user.userPasswordHistory:
                    previous_salt = user.userPreviousPasswordSalt
                    hashed_new_password_previous_salt = hashlib.pbkdf2_hmac('sha256', new_password.encode('utf-8'), previous_salt.encode('utf-8'), 100000).hex()
                    if hashed_new_password_previous_salt == user.userPasswordHistory:
                        user_log = UserLogs(
                            userStatus="Account tried to reuse previous password",
                            userId=user
                        )
                        user_log.save()
                        messages.error(request, "New password must be different from the previous password.")
                        return redirect('update_password')

                # Generate and send OTP
                otp = ''.join(random.choices(string.digits, k=6))
                
                # Check for existing OTP
                try:
                    otp_record = UserTOTP.objects.get(userId=user)
                    otp_record.tOtp = otp
                    otp_record.tOtpCreationTimestamp = timezone.now()
                    otp_record.save()
                except UserTOTP.DoesNotExist:
                    UserTOTP.objects.create(userId=user, tOtp=otp, tOtpCreationTimestamp=timezone.now())

                try:
                # Send email with OTP
                    send_mail(
                        'Your OTP Code for Password Update',
                        f'Your OTP code is {otp}',
                        'from@example.com',
                        [user.userEmailAddress],
                        fail_silently=False,
                    )

                    # Log OTP request for password update
                    user_log = UserLogs(
                        userStatus="OTP requested for password update",
                        userId=user
                    )
                    user_log.save()

                    messages.success(request, 'OTP has been sent to your email. Please enter the OTP to update your password.')
                    return render(request, 'update_password_otp.html', {
                        'email': user.userEmailAddress,
                        'new_password': hashed_new_password_current_salt,
                        'new_salt': salt
                    })
                except (smtplib.SMTPException, Exception) as e:
                    messages.error(request, "Something unexpected happened. Please try again later.")
                    return redirect('update_password')

            except User.DoesNotExist:
                messages.error(request, "User not found.")
                return redirect('login')

        return render(request, 'update_password.html')
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def update_password_otp_view(request):
    try:
        if 'user_id' not in request.session:
            return redirect('login')

        if request.method == 'POST':
            otp_input = sanitize_input(request.POST.get('otp'))
            email = sanitize_input(request.POST.get('email'))
            new_password = sanitize_input(request.POST.get('new_password'))
            new_salt = sanitize_input(request.POST.get('new_salt'))

            # Check if OTP input is numeric
            if not otp_input.isdigit():
                messages.error(request, 'OTP must contain only numbers.')
                return render(request, 'update_password_otp.html', {
                    'email': email,
                    'new_password': new_password,
                    'new_salt': new_salt,
                    'otp': otp_input
                })

            otp_record = UserTOTP.objects.filter(userId__userEmailAddress=email).first()

            if otp_record:
                # Convert the stored OTP to string and pad it to 6 digits
                stored_otp_padded = str(otp_record.tOtp).zfill(6)

                if otp_input == stored_otp_padded and otp_record.tOtpCreationTimestamp + timedelta(minutes=15) > timezone.now():
                    user = otp_record.userId

                    user.userPasswordHistory = user.userHashedPassword
                    user.userPreviousPasswordSalt = user.userPasswordSalt
                    user.userHashedPassword = new_password
                    user.userPasswordSalt = new_salt
                    user.save()

                    user_log = UserLogs(
                        userStatus="Password updated successfully",
                        userId=user
                    )
                    user_log.save()

                    messages.success(request, "Password updated successfully.")
                    return redirect('profile')
                else:
                    messages.error(request, 'Invalid or expired OTP.')
                    return render(request, 'update_password_otp.html', {
                        'email': email,
                        'new_password': new_password,
                        'new_salt': new_salt,
                        'otp': otp_input
                    })
        return redirect('index')
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def update_details_view(request):
    try:
        if 'user_id' not in request.session:
            return redirect('login')
        
        try:
            user = User.objects.get(pk=request.session['user_id'])

            if request.method == 'POST':
                new_first_name = sanitize_input(request.POST['first_name'])
                new_last_name = sanitize_input(request.POST['last_name'])
                new_phone = sanitize_input(request.POST['phone'])

                # Check for existing phone number
                if User.objects.filter(userPhoneNumber=new_phone).exclude(pk=user.pk).exists():
                    user_log = UserLogs(
                        userStatus="Account tried to update HP with preexisting",
                        userId=user
                    )
                    user_log.save()
                    messages.error(request, "Phone number already in use.")
                    return redirect('update_details')
                
                # Validate phone number
                if not re.match(r'^\d{8}$', new_phone):
                    user_log = UserLogs(
                        userStatus="Account tried to put invalid HP",
                        userId=user
                    )
                    messages.error(request, "Please enter an 8-digit phone number.")
                    return redirect('update_details')
                
                user_log = UserLogs(
                    userStatus="Account has updated their details",
                    userId=user
                )
                user_log.save()
                # Update the user details
                user.userFirstName = new_first_name
                user.userLastName = new_last_name
                user.userPhoneNumber = new_phone
                user.save()

                messages.success(request, "Details updated successfully.")
                return redirect('profile')

            context = {
                'first_name': user.userFirstName,
                'last_name': user.userLastName,
                'phone': user.userPhoneNumber
            }
            return render(request, 'update_details.html', context)
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect('login')
        
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def otp_view(request):
    try:
        if 'user_id' in request.session:
            return redirect('index')

        otp_pre_fill = request.GET.get('otp', '')  # Get OTP from URL parameters if available
        email_pre_fill = request.GET.get('email', '')  # Get email from URL parameters if available
        action = request.GET.get('action', 'none')  # Get action from URL parameters if available

        if request.method == 'POST':
            otp_input = sanitize_input(request.POST.get('otp'))
            email = sanitize_input(request.POST.get('email'))
            action = sanitize_input(request.POST.get('action'))

            # Check if OTP input is numeric
            if not otp_input.isdigit():
                messages.error(request, 'OTP must contain only numbers.')
                return render(request, 'otp.html', {'action': action, 'otp': otp_input, 'email': email})

            otp_record = UserTOTP.objects.filter(userId__userEmailAddress=email).first()

            if otp_record:
                # Convert the stored OTP to string and pad it to 6 digits
                stored_otp_padded = str(otp_record.tOtp).zfill(6)

                if otp_input == stored_otp_padded and otp_record.tOtpCreationTimestamp + timedelta(minutes=15) > timezone.now():
                    user = otp_record.userId
                    if action == 'register':
                        user.isVerified = True
                        user.save()

                        # Log successful account verification
                        user_log = UserLogs(
                            userStatus="Account verified successfully",
                            userId=user
                        )
                        user_log.save()

                        return redirect('complete_registration')
                    elif action == 'login':
                        return redirect(reverse('complete_login') + f'?email={email}')
                else:
                    messages.error(request, 'Invalid or expired OTP.')
                    return render(request, 'otp.html', {'action': action, 'otp': otp_input, 'email': email})
            else:
                messages.error(request, 'Invalid or expired OTP.')
                return render(request, 'otp.html', {'action': action, 'otp': otp_input, 'email': email})

        return render(request, 'otp.html', {'action': action, 'otp': otp_pre_fill, 'email': email_pre_fill})
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def complete_login_view(request):
    try:
        if 'user_id' in request.session:
            
            if request.session['user_role'] == 'Administrator':
                return redirect('adminConsole')
            
            return redirect('index')

        email = request.GET.get('email')
        try:
            request.session.cycle_key()  # Rotate session ID to prevent session fixation

            user = User.objects.get(userEmailAddress=email)
            request.session['user_id'] = user.userId
            request.session['user_email'] = user.userEmailAddress
            request.session['user_role'] = user.accountRoleId.accountRoleName

            user_log = UserLogs(
                userStatus="Login Successful",
                userId=user
            )
            user_log.save()

            return redirect('index')
        except User.DoesNotExist:
            messages.error(request, "User does not exist.")
            return redirect('login')
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def complete_registration_view(request):
    try:
        if 'user_id' in request.session:
            return redirect('index')
        messages.success(request, "Registration successful!")
        return redirect('login')
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def adminConsole(request):
    try:
        if 'user_id' not in request.session:
            return redirect('index') 
        
        elif request.session.get('user_role') != 'Administrator':
            return redirect ('index')        
        try:
            user = User.objects.get(pk=request.session['user_id'])
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect('index')
   
        # Get all user objects except the current user
        user_list = User.objects.exclude(pk=user.pk)

        context = {
            'first_name': user.userFirstName,
            'last_name': user.userLastName,
            'email': user.userEmailAddress,
            'role': user.accountRoleId.accountRoleName,
            'user_list': user_list,
        }

        return render(request, 'admin_console.html', context)
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def adminVerification(request):
    
    try:
        if 'user_id' not in request.session:
            return redirect('index') 

        elif request.session.get('user_role') != 'Administrator':
            return redirect ('index')
        
        if request.method == 'POST':
            admin_password = request.POST.get('admin_password')
            action_type = request.POST.get('action_type')
            user_email = request.POST.get('user_email')
            
            # Validate password
            if not re.match(r'^.{8,}$', admin_password):
                messages.error(request, "Password is incorrect.")
                return redirect('adminConsole')
            
            try:
                user = User.objects.get(pk=request.session['user_id'])

                salt = user.userPasswordSalt
                hashed_password = hashlib.pbkdf2_hmac('sha256', admin_password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

                if hashed_password == user.userHashedPassword:
                    if action_type == 'delete_account':
                        return delete_account(request, user_email)
                    
                    elif action_type == 'reset_accountpw':
                        return redirect('reset_accountpw', userEmailAddress=user_email)
                    
                else:
                    UserLogs.objects.create(userStatus="Password verification fail", userId=user)
                    messages.error(request, "Invalid password.")
            except User.DoesNotExist:
                messages.error(request, "No such user found.")
        
        return redirect('adminConsole')
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def delete_account(request, user_email):
    
    try:
        if 'user_id' not in request.session:
            return redirect('index') 
        
        elif request.session.get('user_role') != 'Administrator':
            return redirect ('index')

        current_user_id = request.session['user_id']
        email = user_email

        if not email:
            messages.error(request, "No email provided.")
            return redirect('adminConsole')

        try:
            user_to_delete = User.objects.get(userEmailAddress=email)

            if user_to_delete.pk == current_user_id:
                messages.error(request, "You cannot delete your own account.")
                return redirect('adminConsole')

            # Collect all sessions for the user to delete
            user_sessions = []
            user_id_str = str(user_to_delete.pk)
            for session in Session.objects.all():
                session_data = session.get_decoded()
                if session_data.get('_auth_user_id') == user_id_str:
                    user_sessions.append(session)

            # Now delete all collected sessions
            for session in user_sessions:
                session.delete()

            user_to_delete.delete()
            messages.success(request, 'Account deleted successfully.')

        except User.DoesNotExist:
            messages.error(request, 'User not found.')

        # After deleting the user, fetch the updated user list excluding the current user
        user_list = User.objects.exclude(pk=current_user_id)

        context = {
            'user_list': user_list,
        }

        return render(request, 'admin_console.html', context)
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def reset_accountpw(request, userEmailAddress):
    
    try:
        if 'user_id' not in request.session:
            return redirect('index') 
        
        elif request.session.get('user_role') != 'Administrator':
            return redirect ('index')
                
        if request.method == 'POST':
            user_email = request.POST.get('userEmailAddress')

            new_password = sanitize_input(request.POST['new_password'])
            confirm_new_password = sanitize_input(request.POST['confirm_new_password'])

            # Validate password
            if not re.match(r'^.{8,}$', new_password):
                messages.error(request, "Password must be at least 8 characters long.")
                return redirect('reset_accountpw', userEmailAddress=user_email)
            
            if new_password != confirm_new_password:
                try:
                    user = User.objects.get(userEmailAddress=user_email)
                    user_log = UserLogs(
                        userStatus="Admin: Account could not match their password",
                        userId=user
                    )
                    user_log.save()
                except User.DoesNotExist:
                    messages.error(request, "User not found.")
                    return redirect('adminConsole')
                    
                messages.error(request, "New passwords do not match.")
                return redirect('reset_accountpw', userEmailAddress=user_email)

            try:
                user = User.objects.get(userEmailAddress=user_email)
                salt = user.userPasswordSalt
                hashed_new_password = hashlib.pbkdf2_hmac('sha256', new_password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

                if hashed_new_password == user.userHashedPassword:
                    user_log = UserLogs(
                        userStatus="Admin: Account tried to reuse current password",
                        userId=user
                    )
                    user_log.save()
                    messages.error(request, "New password must be different from the current password.")
                    return redirect('reset_accountpw', userEmailAddress=user_email)

                if user.userPasswordHistory:
                    previous_salt = user.userPreviousPasswordSalt
                    hashed_new_password_previous_salt = hashlib.pbkdf2_hmac('sha256', new_password.encode('utf-8'), previous_salt.encode('utf-8'), 100000).hex()
                    if hashed_new_password_previous_salt == user.userPasswordHistory:
                        user_log = UserLogs(
                            userStatus="Admin: Account tried to reuse previous password",
                            userId=user
                        )
                        user_log.save()
                        messages.error(request, "New password must be different from the previous password.")
                        return redirect('reset_accountpw', userEmailAddress=user_email)

                user.userHashedPassword = hashed_new_password
                user.save()

                user_log = UserLogs(
                    userStatus="Admin: Password updated successfully",
                    userId=user
                )
                user_log.save()

                messages.success(request, 'Password has been updated successfully.')
                return redirect('adminConsole')

            except User.DoesNotExist:
                messages.error(request, "User not found.")
                return redirect('adminConsole')

        elif request.method == 'GET':

            context = {
                'user': {
                    'email': userEmailAddress,
                }
            }

            return render(request, 'reset_staff_password.html', context)
        else:
            return redirect('adminConsole')
        
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def accountCreate(request):
    
    try:
        if 'user_id' not in request.session:
            return redirect('index') 

        elif request.session.get('user_role') != 'Administrator':
            return redirect ('index')
        
        if request.method == 'POST':
            first_name = sanitize_input(request.POST['first_name'])
            last_name = sanitize_input(request.POST['last_name'])
            email = sanitize_input(request.POST['email'])
            phone = sanitize_input(request.POST['phone'])
            password = sanitize_input(request.POST['password'])
            confirm_password = sanitize_input(request.POST['confirm_password'])

            # Basic validation
            if not first_name or not last_name or not email or not phone or not password or not confirm_password:
                messages.error(request, "All fields are required.")
                return redirect('accountCreate')

            # Validate email
            if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
                messages.error(request, "Invalid email address.")
                return redirect('accountCreate')

            # Validate phone number
            if not re.match(r'^\d{8}$', phone):
                messages.error(request, "Please enter an 8-digit phone number.")
                return redirect('accountCreate')
            
            # Validate password
            if not re.match(r'^.{8,}$', password):
                messages.error(request, "Password must be at least 8 characters long.")
                return redirect('accountCreate')

            # Validate password match
            if password != confirm_password:
                messages.error(request, "Passwords do not match.")
                return redirect('accountCreate')
            
            # Check password against common passwords
            try:
                validate_password(password)
            except ValidationError as e:
                messages.error(request, "Password is too common. Please choose a stronger password.")
                return redirect('accountCreate')

            # Check for existing user
            if User.objects.filter(userEmailAddress=email).exists():
                messages.error(request, "Email address already in use.")
                return redirect('accountCreate')
            
            # Check for existing phone number
            if User.objects.filter(userPhoneNumber=phone).exists():
                messages.error(request, "Phone number already in use.")
                return redirect('accountCreate')

            # Generate password salt and hash the password
            salt = os.urandom(16).hex()
            hashed_password = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

            # Fetch the "Staff" role
            try:
                staff_role = Role.objects.get(accountRoleId=2)
            except Role.DoesNotExist:
                messages.error(request, "Staff role does not exist.")
                return redirect('accountCreate')

            # Save the user to the database with isVerified set to True
            user = User(
                userFirstName=first_name,
                userLastName=last_name,
                userHashedPassword=hashed_password,
                userPasswordSalt=salt,
                userPhoneNumber=phone,
                userEmailAddress=email,
                userCreationTimestamp=timezone.now(),
                accountRoleId=staff_role,
                isVerified=True 
            )

            user.save()
            
            messages.success(request, "Staff account created successfully.")
            return redirect('accountCreate')

        return render(request, 'create_staff_account.html')
    
    except:
        return redirect('error')


@ratelimit(key='ip', rate='10/m', block=True)
def reset_password_request_view(request):
    try:
        if 'user_id' in request.session:
            return redirect('index')

        if request.method == 'POST':
            email = sanitize_input(request.POST.get('email'))

            # Generate a reset token
            reset_token = ''.join(random.choices(string.ascii_letters + string.digits, k=100))

            # Clear all expired reset tokens for all users
            User.objects.filter(resetTokenCreationTimestamp__lt=timezone.now() - timedelta(minutes=15)).update(resetToken=None, resetTokenCreationTimestamp=None)

            try:
                user = User.objects.get(userEmailAddress=email)

                user.resetToken = reset_token
                user.resetTokenCreationTimestamp = timezone.now()

                # Send reset password email
                reset_url = request.build_absolute_uri(reverse('reset_password') + f'?token={reset_token}')
                try:
                    send_mail(
                        'Your Password Reset Link',
                        f'Click the link below to reset your password:\n\n{reset_url}',
                        'from@example.com',
                        [email],
                        fail_silently=False,
                    )
                    user.save()
                    
                    # Log OTP request for password reset request
                    user_log = UserLogs(
                        userStatus="OTP requested for password reset",
                        userId=user
                    )
                    user_log.save()
                except (smtplib.SMTPException, Exception) as e:
                    messages.error(request, "Something went wrong. Please try again later.")
                    return redirect('reset_password_request')

            except User.DoesNotExist:
                # Introduce a random delay to make response times consistent, prevents attackers from enumerating email addresses
                delay_time = random.uniform(2.2, 2.4)
                time.sleep(delay_time)
                pass

            messages.success(request, "A password reset link has been sent to your email if your account exists in the database.")
            return redirect('login')

        return render(request, 'reset_password_request.html')

    except Exception as e:
        messages.error(request, "An unexpected error occurred. Please try again later.")
        return redirect('error')


@ratelimit(key='ip', rate='10/m', block=True)
def reset_password_view(request):
    try:
        if 'user_id' in request.session:
            return redirect('index')

        
        token = request.GET.get('token')

        try:
            user = User.objects.get(resetToken=token)

            # Check if the token is expired or invalid
            if user.resetToken != token or user.resetTokenCreationTimestamp < timezone.now() - timedelta(minutes=15):
                messages.error(request, "Password reset link has expired. Please request for another password reset link.")
                return redirect('reset_password_request')
        except User.DoesNotExist:
            messages.error(request, "Password reset link has expired. Please request for another password reset link.")
            return redirect('reset_password_request')

        if request.method == 'POST':
            new_password = sanitize_input(request.POST.get('new_password'))
            confirm_new_password = sanitize_input(request.POST.get('confirm_password'))
            
            # Check password against common passwords
            try:
                validate_password(new_password)
            except ValidationError as e:
                messages.error(request, "Password is too common. Please choose a stronger password.")
                return redirect(reverse('reset_password') + f'?token={token}')

            if new_password != confirm_new_password:
                messages.error(request, "Passwords do not match.")
                return redirect(reverse('reset_password') + f'?token={token}')

            if len(new_password) < 8:
                messages.error(request, "Password must be at least 8 characters long.")
                return redirect(reverse('reset_password') + f'?token={token}')

            try:
                salt = os.urandom(16).hex()
                hashed_password = hashlib.pbkdf2_hmac('sha256', new_password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

                user.userPasswordHistory = user.userHashedPassword
                user.userPreviousPasswordSalt = user.userPasswordSalt
                user.userHashedPassword = hashed_password
                user.userPasswordSalt = salt
                user.resetToken = None
                user.resetTokenCreationTimestamp = None
                user.save()

                user_log = UserLogs(
                    userStatus="Password reset successfully",
                    userId=user
                )
                user_log.save()

                messages.success(request, "Password reset successfully. Please log in with your new password.")
                return redirect('login')
            except User.DoesNotExist:
                messages.error(request, "Invalid or expired reset token.")
                return redirect('login')

        return render(request, 'reset_password.html', {'token': token})
    
    except:
        return redirect('error')
