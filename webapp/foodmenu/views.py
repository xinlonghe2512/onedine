from django.shortcuts import render, get_object_or_404, redirect
from .models import *
import base64
from .forms import *
from django_ratelimit.decorators import ratelimit
from django.contrib.auth.models import User
from django.db.models import F, Subquery, OuterRef
from django.contrib import messages
from django.http import HttpResponse
# Create your views here.

@ratelimit(key='ip', rate='10/m', block=True)
def menu_manage(request):
    try:
        
        if 'user_id' not in request.session:
            return redirect('login') 
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index')
        food_items = FoodMenu.objects.all()  # Retrieve all food items from the database
        for item in food_items:
            if item.foodItemImage:
                # Encode binary data to Base64
                base64_encoded = base64.b64encode(item.foodItemImage)
                
                # Decode bytes to UTF-8 string (for displaying or storing)
                item.base64_string = base64_encoded.decode('utf-8')
            else:
                item.base64_string = None  # Handle case where image is not present or empty
        
        return render(request, 'manage_menu.html', {'food_items': food_items})
    
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def delete_item(request, entry_id):
    try:
        if 'user_id' not in request.session:
            return redirect('login') 
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index')
        entry = get_object_or_404(FoodMenu, foodItemId=entry_id)
        
        if request.method == 'POST':  # Proceed with deletion if request is POST
            entry.delete()
            return redirect('menumanage')  # Replace 'menu_manage' with the name of your URL pattern for the menu management view
        
    except:
        return redirect('error')

@ratelimit(key='ip', rate='10/m', block=True)
def edit_item(request, entry_id):
    
    try:
        if 'user_id' not in request.session:
            return redirect('login') 
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index')
        entry = get_object_or_404(FoodMenu, foodItemId=entry_id)
        
        if request.method == 'POST':
            form = FoodEditForm(request.POST, request.FILES, instance=entry)
            
            if form.is_valid():
                food_item = form.save(commit=False)
                if request.FILES.get('foodItemImage'):
                    food_item.foodItemImage = request.FILES['foodItemImage'].read()  # Convert to binary
                food_item.save()
                userEmail = request.session.get('user_email')
                log_description = "%s edited %s" % (userEmail, food_item.foodItemName)
                FoodItemLog.objects.create(logDescription = log_description,foodItemId = food_item,actionBy = request.session.get('user_id') )
            
                
                return redirect('menumanage')
        else:
            form = FoodEditForm(instance=entry)
        
        if entry.foodItemImage:
            form.base64_string = base64.b64encode(entry.foodItemImage).decode("utf-8")
        return render(request, 'edit_menu.html', {'form': form})
    
    except:
        return redirect('error')
    
@ratelimit(key='ip', rate='10/m', block=True)
def create_item(request):
    try:
        if 'user_id' not in request.session:
            return redirect('login') 
        elif request.session.get('user_role') != 'Service Staff':
            return redirect ('index')
        if request.method == 'POST':
            form = FoodForm(request.POST, request.FILES)
            if form.is_valid():
                food_item = form.save(commit=False)
                if request.FILES.get('foodItemImage'):
                    food_item.foodItemImage = request.FILES['foodItemImage'].read()  # Convert to binary
                food_item.save()
                userEmail = request.session.get('user_email')
                log_description = "%s created %s" % (userEmail, food_item.foodItemName)
                FoodItemLog.objects.create(logDescription = log_description,foodItemId = food_item,actionBy = request.session.get('user_id') )
                return redirect('menumanage')  # Replace with the name of your URL pattern for the menu management page
        
        else:
            initial_data = {
                'foodItemName': '',  # Replace with actual initial values
                'foodItemDescription': '',
                'foodItemAllergenInfo': '',
                'foodItemCategory': '',
                'foodItemCost': 1.00,  # Replace with actual initial values
                # You can add more fields here as needed
            }
            form = FoodForm(initial=initial_data)
            
        return render(request, 'create_menu.html', {'form': form})
    
    except:
        return redirect('error')