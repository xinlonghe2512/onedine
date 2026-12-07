from django.shortcuts import render
from .forms import *
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from .models import *
from django.contrib import messages
from django.db.models import F, Subquery, OuterRef
from django_ratelimit.decorators import ratelimit
from django.utils.html import escape
import datetime


def check_reservations(user_id):
    # Get the single checked-in reservation for the user
    reservation_exists = Reservation.objects.filter(reservationStatus='Checked In', userId=user_id ).exists()
    
    return reservation_exists

def check_table(table_num):
    # Check if the table number is already in use
    table_exists = ReservationLog.objects.filter(
        tableNumber=table_num,
        reservationId__reservationStatus="Checked In"
    ).exists()
    
    return table_exists

def sanitize_input(input_str):
    return escape(input_str)

@ratelimit(key='ip', rate='10/m', block=True)
def index(request):
    try:
        if 'user_id' not in request.session:
            return redirect('login')
        
        try:
            currentid=(request.session['user_id'])

            user = User.objects.get(pk=request.session['user_id'])
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect('login')  

        if user.accountRoleId.accountRoleId != 1:
            messages.error(request, "You do not have permission to view this page.")
            return redirect('index')
        # Fetch existing reservations for the logged-in user
        reservations = Reservation.objects.filter(userId=user.userId)

        form = ReservationForm()  # Create a new empty form for booking

        return render(request, 'create_reservation.html', {'form': form, 'reservations': reservations})
    
    except:
        return redirect('error')


@ratelimit(key='ip', rate='10/m', block=True)
def create_reservation(request):
    
    try:
        if 'user_id' not in request.session:
            return redirect('login')

        try:
            user = User.objects.get(pk=request.session['user_id'])
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect('login')

        if user.accountRoleId.accountRoleId != 1:
            messages.error(request, "You do not have permission to view this page.")
            return redirect('index')
        if request.method == 'POST':
            form = ReservationForm(request.POST)
            if form.is_valid():
                reservation = form.save(commit=False)
                reservation.userId = user # Assuming you have a user field in your Reservation model
                reservation.reservationDateTime = form.cleaned_data['reservationDateTime']
                reservation_date = form.cleaned_data['reservationDate']
                existing_reservations = Reservation.objects.filter(userId=user,reservationDateTime__date=reservation_date)
            
                if existing_reservations.exists():
                    messages.error(request, 'You already have a reservation at this date .')
                    return redirect('reservation')

                reservation.save()
                messages.success(request, "Reservation created successfully.")
            return redirect('reservation')  # Change to your desired redirect after successful reservation
        else:
            messages.error(request, "Reservation could not be created. Please check the form.")
        
        return render(request, 'create_reservation.html', {'form': form})
    
    except:
        return redirect('error')


@ratelimit(key='ip', rate='10/m', block=True)
def delete_reservation(request, entry_id):
    try:
        
        if 'user_id' not in request.session:
            return redirect('login')

        try:
            user = User.objects.get(pk=request.session['user_id'])
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect('login')

        if user.accountRoleId.accountRoleId != 1:
            messages.error(request, "You do not have permission to view this page.")
            return redirect('index')
        
        entry = get_object_or_404(Reservation, reservationId=entry_id)
        today = datetime.date.today()
        reservation_date = entry.reservationDateTime.date()
        difference_in_days = (reservation_date - today).days

        # Check if less than one day left until the reservation date
        if difference_in_days < 1:
            messages.error(request, "You cannot delete this reservation as less than one day is left until the reservation date.")
            return redirect('reservation')
        if user.userId == entry.userId_id:
            if request.method == 'POST':  # Proceed with deletion if request is POST
                entry.delete()
                return redirect('reservation') 
            
    except:
        return redirect('error')
    

@ratelimit(key='ip', rate='10/m', block=True)
def edit_reservation(request, entry_id):
    try:
        
        if 'user_id' not in request.session:
            return redirect('login')

        try:
            user = User.objects.get(pk=request.session['user_id'])
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect('login')

        if user.accountRoleId.accountRoleId != 1:
            messages.error(request, "You do not have permission to view this page.")
            return redirect('index')

        entry = get_object_or_404(Reservation, reservationId=entry_id)

        if entry.userId_id != user.userId:
            messages.error(request, "You do not have permission to edit this reservation.")
            return redirect('reservation')
        
        today = datetime.date.today()
        reservation_date = entry.reservationDateTime.date()
        difference_in_days = (reservation_date - today).days

        # Check if less than one day left until the reservation date
        if difference_in_days < 1:
            messages.error(request, "You cannot edit this reservation as less than one day is left until the reservation date.")
            return redirect('reservation')

        if request.method == 'POST':
            form = ReservationForm(request.POST, instance=entry)
            if form.is_valid():
                reservation = form.save(commit=False)
                reservation.reservationDateTime = form.cleaned_data['reservationDateTime']
                
                # Check for existing reservations for this user on the same date and time
                reservation_date = form.cleaned_data['reservationDate']
                existing_reservations = Reservation.objects.filter(
                    userId=user,
                    reservationDateTime__date=reservation_date
                ).exclude(pk=entry.reservationId)  # Exclude the current reservation being edited
                
                if existing_reservations.exists():
                    messages.error(request, 'You already have a reservation at this date and time.')
                    return render(request, 'edit_reservation.html', {'form': form, 'entry_id': entry_id})
                
                reservation.save()
                messages.success(request, "Reservation updated successfully.")
                return redirect('reservation')
            
        else:
            form = ReservationForm(instance=entry)
        
        return render(request, 'edit_reservation.html', {'form': form, 'entry_id': entry_id})
    
    except:
        return redirect('error')
    
@ratelimit(key='ip', rate='10/m', block=True)
def management_view_reservation(request):
    try:
    
        if 'user_id' not in request.session:
            return redirect('login') 
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index') 
        
        form = ReservationSearchForm(request.GET)
        # Get the reservation logs
        reservation_logs = ReservationLog.objects.filter(reservationId=OuterRef('pk'))

        # Find all reservations, join with the user table, and get the table number from the ReservationLog table
        reservations = Reservation.objects.select_related('userId').annotate(
            userFirstName=F('userId__userFirstName'),
            userLastName=F('userId__userLastName'),
            tableNumber=Subquery(reservation_logs.values('tableNumber')[:1])
        ).order_by('reservationDateTime')

        # Pass the reservations to the template
        return render(request, 'manage_reservation.html', {'form': form,'reservations': reservations})
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def update_reservationStatus(request, reservation_id):
   
    try:
        try:
            # Get the currently logged-in user
            user = User.objects.get(pk=request.session['user_id'])
            
        except User.DoesNotExist:
            # Handle the case where the user is not found
            messages.error(request, "User not found.")
            return redirect('login')
        
        # Check if the request is a POST request
        if request.method == 'POST':

            # Get the reservation and reservation log entries
            entry = get_object_or_404(Reservation, reservationId=reservation_id)
            
            # Update the reservation status and table number based on current status
            if entry.reservationStatus == "Reserved":
                
                # Check if the user already has a checked-in reservation
                if check_reservations(entry.userId):
                    messages.error(request, "The current user already has a checked-in reservation.")
                    return redirect('management_view_reservation')
                
                # Get the table number from the form
                table_number = int(sanitize_input(request.POST.get('table_number')))
                
                if table_number < 1 or table_number > 2147483647:
                    messages.error(request, "Table number must be a valid number.")
                    return redirect('management_view_reservation')
                
                # Check if the table number is already in use
                if check_table(table_number):
                    messages.error(request, "Someone is already checked in at this table. Please choose another table.")
                    return redirect('management_view_reservation')
                
                entry.reservationStatus = "Checked In"
                ReservationLog.objects.create(reservationId=entry, tableNumber=table_number, checkedInBy=user)
                tableNumberEntry = get_object_or_404(ReservationLog, reservationId=reservation_id)
                tableNumberEntry.tableNumber = table_number
                tableNumberEntry.checkedInBy = user  
                
            elif entry.reservationStatus == "Checked In":
                tableNumberEntry = get_object_or_404(ReservationLog, reservationId=reservation_id)
                entry.reservationStatus = "Checked Out"

            # Save the updated reservation entry
            entry.save()
            
            # Save the updated reservation log entry
            tableNumberEntry.save()
            
            # Redirect to the management view and display all reservations
            return redirect('management_view_reservation')
        
        # If the request is not a POST request, redirect to the management view
        else:
            return redirect('management_view_reservation')
        
    except:
        return redirect('error')

    
@ratelimit(key='ip', rate='10/m', block=True)
def search_reservations(request):
    try:
        try:
            # Get the currently logged-in user
            user = User.objects.get(pk=request.session['user_id'])
        except User.DoesNotExist:
            # Handle the case where the user is not found
            messages.error(request, "User not found.")
            return redirect('login')
        
        form = ReservationSearchForm(request.GET)
        # Get the reservation logs
        reservation_logs = ReservationLog.objects.filter(reservationId=OuterRef('pk'))

        # Find all reservations, join with the user table, and get the table number from the ReservationLog table
        reservations = Reservation.objects.select_related('userId').annotate(
            userFirstName=F('userId__userFirstName'),
            userLastName=F('userId__userLastName'),
            tableNumber=Subquery(reservation_logs.values('tableNumber')[:1])
        )

        if form.is_valid():
            search_by = form.cleaned_data['search_by']
            search_term = form.cleaned_data['search_term']
            
            if search_by and search_term:
                filter_kwargs = {f"{search_by}__icontains": search_term}
                reservations = reservations.filter(**filter_kwargs)

        return render(request, 'manage_reservation.html', {'form': form, 'reservations': reservations})
    
    except:
        return redirect('error')
    