from django.shortcuts import render, get_object_or_404, redirect
from django_ratelimit.decorators import ratelimit
from foodmenu.models import FoodMenu
from .models import Order
import base64
from decimal import Decimal
from django.db.models import Sum
from django.utils.html import escape
from reservation.models import ReservationLog, Reservation
from django.db.models import F, Subquery, OuterRef
from .forms import OrderSearchForm
from django.contrib import messages

def sanitize_input(input_str):
    return escape(input_str)

def check_reservations(request):
    
    # Get the single checked-in reservation for the user
    reservation_exists = Reservation.objects.filter(reservationStatus='Checked In', userId=request.session['user_id']).exists()
    
    if reservation_exists:
        return True
    else:
        return False

# Order functionality
@ratelimit(key='ip', rate='10/m', block=True)
def order_menu(request):
    
    try: 
        if 'user_id' not in request.session:
            del request.session['reservation_id']
            return redirect('login') 
        
        elif request.session.get('user_role') != 'Customer':
            del request.session['reservation_id']
            return redirect ('index')
        
        elif request.session.get('reservation_id') == None:
            return redirect('index')
        
        elif check_reservations(request) == False:
            del request.session['reservation_id']
            return redirect('index')
        
        food_items = FoodMenu.objects.all()  # Retrieve all food items from the database
        for item in food_items:
            if item.foodItemImage:
                base64_encoded = base64.b64encode(item.foodItemImage)
                item.base64_string = base64_encoded.decode('utf-8')  # Decode bytes to UTF-8 string (for displaying or storing)
            else:
                item.base64_string = None  # Handle case where image is not present or empty

        return render(request, 'order_menu.html', {'food_items': food_items})
    
    except:
        return redirect('error')

def convert_to_base64(image):
    if image:
            base64_encoded = base64.b64encode(image)
            base64_string = base64_encoded.decode('utf-8')  # Decode bytes to UTF-8 string (for displaying or storing)
    else:
        base64_string = None  # Handle case where image is not present or empty
    
    return base64_string

@ratelimit(key='ip', rate='10/m', block=True)
def order_history(request):
    try:
        if 'user_id' not in request.session:
            del request.session['reservation_id']
            return redirect('login') 
        
        elif request.session.get('reservation_id') == None:
            return redirect('index')

        elif request.session.get('user_role') != 'Customer':
            del request.session['reservation_id']
            return redirect ('index')
        
        elif check_reservations(request) == False:
            del request.session['reservation_id']
            return redirect('index')
        
        # Fetch all orders that match the given reservation_id
        reservation_id = request.session['reservation_id']
        orders = Order.objects.filter(reservationId=reservation_id)
        
        try:
            # Get the single checked-in reservation for the user
            reservation = get_object_or_404(Reservation, reservationStatus='Checked In', userId=request.session['user_id'])

            # Get the corresponding reservation log entry
            reservation_log = get_object_or_404(ReservationLog, reservationId=reservation.reservationId)
            
        except:
            # Redirect to the index page if no reservation is found
            return redirect('index')
   

        # Prepare the data to pass to the template
        context = {
            'reservation_id': reservation.reservationId,
            'table_number': reservation_log.tableNumber,
            'number_of_pax': reservation.numberOfGuest,
            'reservation_datetime': reservation.reservationDateTime,
        }

        # Calculate the total cost for each order and the overall total cost
        orders_with_costs = []
        total_cost = 0

        for order in orders:
            # Calculate the total cost for this order
            quantity = int(order.orderQuantity)
            order_total = quantity * order.foodItemId.foodItemCost
            orders_with_costs.append({
                'order': order,
                'order_image': convert_to_base64(order.foodItemId.foodItemImage),
                'order_total': order_total
            })
            total_cost += order_total
            

        # Define the tax rate and calculate tax
        tax_rate = 0.09  
        tax = float(total_cost) * tax_rate

        # Calculate the final cost
        final_cost = float(total_cost) + tax

        # Pass the orders and calculated values to the template
        return render(request, 'order_history.html', {
            'cart_items': orders_with_costs,
            'total_cost': f"{total_cost:.2f}",
            'tax': f"{tax:.2f}",
            'final_cost': f"{final_cost:.2f}",
            'reservation_id': reservation_id,
            **context
        })
        
    except:
        return redirect('error')


# Cart functionality
@ratelimit(key='ip', rate='10/m', block=True)
def add_to_cart(request, item_id):
    try:
        if 'user_id' not in request.session:
            del request.session['reservation_id']
            return redirect('login') 

        elif request.session.get('user_role') != 'Customer':
            del request.session['reservation_id']
            return redirect ('index')
        
        elif request.session.get('reservation_id') == None:
            return redirect('index')
        
        elif check_reservations(request) == False:
            del request.session['reservation_id']
            return redirect('index')
        
        # verify if item exists in db
        if FoodMenu.objects.filter(foodItemId=item_id).exists() == False:
            messages.error(request, "Item does not exist.")
            return redirect('order_menu')
        else:
            item = get_object_or_404(FoodMenu, foodItemId=item_id)
        
        try:
            quantity = int(sanitize_input(request.POST.get('quantity', 1)))  # Default to 1 if not provided
            
        except:
            messages.error(request, "Invalid quantity. Please enter a valid quantity.")
            return redirect('order_menu')
        
        if quantity <= 0 or quantity > 2147483647 or type(quantity) != int or quantity == None:
            messages.error(request, "Invalid quantity. Please enter a valid quantity.")
            return redirect('order_menu')

        # Initialize the cart as a list if it doesn't exist
        cart = request.session.get('cart', [])
        
        # Check if the item already exists in the cart
        item_in_cart = next((entry for entry in cart if entry['foodItemId'] == item.foodItemId), None)

        if item_in_cart:
            # If the item exists, update the quantity
            item_in_cart['quantity'] = quantity
        else:
            # If the item does not exist, append it to the cart
            cart.append({'foodItemId': item.foodItemId, 'quantity': quantity})

        # Save the updated cart back to the session
        request.session['cart'] = cart

        messages.success(request, "Item added to cart.")
        return redirect('order_menu')
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def cart_summary(request):
    
    try:
        if 'user_id' not in request.session:
            del request.session['reservation_id']
            return redirect('login') 
        
        elif request.session.get('user_role') != 'Customer':
            del request.session['reservation_id']
            return redirect ('index')
        
        elif request.session.get('reservation_id') == None:
            return redirect('index')
        
        elif check_reservations(request) == False:
            del request.session['reservation_id']
            return redirect('index')
        
        # Get the single checked-in reservation for the user
        reservation = get_object_or_404(Reservation, reservationStatus='Checked In', userId=request.session['user_id'])

        # Get the corresponding reservation log entry
        reservation_log = get_object_or_404(ReservationLog, reservationId=reservation.reservationId)

        # Prepare the data to pass to the template
        context = {
            'reservation_id': reservation.reservationId,
            'table_number': reservation_log.tableNumber,
            'number_of_pax': reservation.numberOfGuest,
            'reservation_datetime': reservation.reservationDateTime,
        }
        
        # add reservation_id to the session
        request.session['reservation_id'] = reservation.reservationId
        
        # Retrieve the cart from the session, defaulting to an empty list if not present
        cart = request.session.get('cart', [])
        cart_items = []  # Initialize an empty list to store cart items with details
        total_cost = float('0.00')  # Initialize total_cost as a float
        GST = float('0.09')  # GST rate as a float

        # Loop through each entry in the cart
        for entry in cart:
            # Retrieve the FoodMenu item corresponding to the foodItemId in the cart entry
            item = get_object_or_404(FoodMenu, foodItemId=entry['foodItemId'])
            quantity = int(entry['quantity']) #Convert quantity to integer

            # Create a dictionary with item details, quantity, and total cost for the item
            item_info = {
                'item': item,
                'item_image': convert_to_base64(item.foodItemImage),
                'quantity': entry['quantity'],
                'total_cost_of_item': item.foodItemCost * quantity  # Calculate the total cost for the item in the cart
            }
            
            # Add the total cost of the current item to the total cost
            total_cost += float(item_info['total_cost_of_item'])
            
            # Add the item information to the cart_items list
            cart_items.append(item_info)
        
        # Calculate the tax based on the total cost and GST rate
        tax = total_cost * GST   
        # Calculate the final cost including tax
        final_cost = total_cost + tax
        
        # Format the total cost, tax, and final cost to 2 decimal places as strings
        total_cost = f"{total_cost:.2f}"
        tax = f"{tax:.2f}"
        final_cost = f"{final_cost:.2f}"
        
        
        
        # Render the cart summary template with the cart items, total cost, tax, and final cost
        return render(request, 'cart_summary.html', { 'cart_items': cart_items, 'total_cost': total_cost, 'tax': tax, 'final_cost': final_cost, **context })
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def remove_from_cart(request, item_id):
    try:
        if 'user_id' not in request.session:
            del request.session['reservation_id']
            return redirect('login')
        
        elif request.session.get('reservation_id') == None:
            return redirect('index')
        
        elif request.session.get('user_role') != 'Customer':
            del request.session['reservation_id']
            return redirect ('index')
        
        elif check_reservations(request) == False:
            del request.session['reservation_id']
            return redirect('index')
        
        cart = request.session.get('cart', [])

        # Remove the item from the cart
        cart = [entry for entry in cart if entry['foodItemId'] != item_id]

        # Save the updated cart back to the session
        request.session['cart'] = cart

        return redirect('cart_summary')
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def update_cart(request, item_id):
    # Check if the user is authenticated and has the correct role
    try:
        
        if 'user_id' not in request.session:

            del request.session['reservation_id']
            return redirect('login')
        
        elif request.session.get('user_role') != 'Customer':
            del request.session['reservation_id']
            return redirect('index')
        
        elif request.session.get('reservation_id') == None:
            return redirect('index')
        
        elif check_reservations(request) == False:
            del request.session['reservation_id']
            return redirect('index')
        
        # Get the updated quantity from the POST request
        try:
            quantity = int(request.POST.get('quantity', 1))
            
            if quantity <= 0 or quantity > 2147483647:
                raise ValueError("Quantity must be greater than zero.")
            
        except (ValueError, TypeError):
            # Redirect to cart summary with an error message if the quantity is invalid
            return redirect('cart_summary')
        
        # Retrieve the cart from the session
        cart = request.session.get('cart', [])
        
        # Find the item in the cart
        item_in_cart = next((entry for entry in cart if entry['foodItemId'] == item_id), None)
        
        if item_in_cart:
            # If the item exists, update the quantity
            item_in_cart['quantity'] = quantity
        else:
            # If the item does not exist, return an error message
            messages.error(request, "Item not found in cart.")
            return redirect('cart_summary')
        
        # Save the updated cart back to the session
        request.session['cart'] = cart
        messages.success(request, "Cart updated successfully.")
        # Redirect to cart summary
        return redirect('cart_summary')
    
    except:
        return redirect('error')


@ratelimit(key='ip', rate='10/m', block=True)
def cart_to_order(request):
    try:
        if 'user_id' not in request.session:
            del request.session['reservation_id']
            return redirect('login') 
        
        elif request.session.get('user_role') != 'Customer':
            del request.session['reservation_id']
            return redirect ('index')
        
        elif request.session.get('reservation_id') == None:
            return redirect('index')
        
        elif check_reservations(request) == False:
            del request.session['reservation_id']
            return redirect('index')
        
        # Retrieve the cart from the session, defaulting to an empty list if not present
        cart = request.session.get('cart', [])
        reservation_id=request.session.get('reservation_id')

        # Loop through each entry in the cart
        for entry in cart:
            # Retrieve the FoodMenu item corresponding to the foodItemId in the cart entry
            # verify if item exists in db
            
            try: 
                if FoodMenu.objects.filter(foodItemId=entry['foodItemId']).exists() == False:
                    messages.error(request, "One of the item in the cart does not exist.")
                    return redirect('cart_summary')
                else:
                    item = get_object_or_404(FoodMenu, foodItemId=entry['foodItemId'])
                    
            except:
                del request.session['cart']
                return redirect('index')
            
            # Create a new order entry for each item in the cart
            order = Order(orderQuantity=entry['quantity'], orderStatus="Notified", reservationId_id=reservation_id, foodItemId=item)
            # Save the order entry to the database
            order.save()
            
        # Clear the cart after moving the items to the Order table
        del request.session['cart']
        
        
        return redirect('order_history')
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def view_order_status(request):    
    try:
        if 'user_id' not in request.session:
            return redirect('login') 
        
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index')
        form = OrderSearchForm(request.GET)
        orders = Order.objects.all().select_related('reservationId').order_by('-orderStatus')
        
        # Fetch corresponding table numbers
        order_with_table_numbers = []
        for order in orders:
            try:
                table_number = ReservationLog.objects.get(reservationId=order.reservationId.reservationId).tableNumber
                food_name = FoodMenu.objects.get(foodItemId=order.foodItemId_id).foodItemName
            except ReservationLog.DoesNotExist:
                table_number = None
            
            order_with_table_numbers.append({
                'order': order,
                'table_number': table_number,
                'food_name': food_name
            })
            
        error_message = None

        return render(request, 'order_status.html', {'form': form,'orders': order_with_table_numbers, 'error_message': error_message})
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def search_order(request):
    try:
        
        if 'user_id' not in request.session:
            return redirect('login') 
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index')
        form = OrderSearchForm(request.GET)
        # Get all order objects 
        orders = Order.objects.all().select_related('reservationId').order_by('-orderStatus')
        
        # Fetch corresponding table numbers
        order_with_table_numbers = []
        for order in orders:
            try:
                table_number = ReservationLog.objects.get(reservationId=order.reservationId.reservationId).tableNumber
                food_name = FoodMenu.objects.get(foodItemId=order.foodItemId_id).foodItemName
            except ReservationLog.DoesNotExist:
                table_number = None
            
            order_with_table_numbers.append({
                'order': order,
                'table_number': table_number,
                'food_name': food_name
            })

        if form.is_valid():
            search_by = form.cleaned_data['search_by']
            search_term = form.cleaned_data['search_term']
            
            if search_by and search_term:
                
                if search_by == 'tableNumber':
                            # Get orders where the related ReservationLog's tableNumber matches the search term
                            # Get reservation IDs where the related ReservationLog's tableNumber matches the search term
                    matching_reservation_ids = ReservationLog.objects.filter(
                        tableNumber__icontains=search_term
                    ).values_list('reservationId', flat=True)

                    # Get orders that match these reservation IDs
                    orders = Order.objects.filter(
                        reservationId__in=matching_reservation_ids
                    ).select_related('reservationId', 'foodItemId')

                elif search_by == 'orderStatus':
                    # Get orders where the orderStatus matches the search term
                    orders = Order.objects.filter(
                        orderStatus__icontains=search_term
                    ).select_related('reservationId', 'foodItemId')

                # Prepare the data for rendering
                order_with_table_numbers = []
                for order in orders:
                    try:
                        reservation_log = ReservationLog.objects.get(reservationId=order.reservationId.reservationId)
                        table_number = reservation_log.tableNumber
                    except ReservationLog.DoesNotExist:
                        table_number = None

                    food_name = order.foodItemId.foodItemName

                    order_with_table_numbers.append({
                        'order': order,
                        'table_number': table_number,
                        'food_name': food_name
                    })
                        
            return render(request, 'order_status.html', {'form': form, 'orders': order_with_table_numbers})
        
    except:
        return redirect('error')


@ratelimit(key='ip', rate='10/m', block=True)
def update_order_status(request, order_id):
    
    try:
        if 'user_id' not in request.session:
            return redirect('login') 
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index') 
        if request.method == 'POST':
            order = get_object_or_404(Order, orderId=order_id)
            order_status = request.POST.get('order_status')
            if order_status in ['Notified', 'Preparing', 'Done']:
                order.orderStatus = escape(order_status)
                order.save()
            return redirect('view_order_status')
        
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def clear_order(request, order_id):
    try:
        if 'user_id' not in request.session:
            return redirect('login') 
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index')
        order = get_object_or_404(Order, orderId=order_id)
        order.delete()
        return redirect('view_order_status')
    
    except:
        return redirect('error')