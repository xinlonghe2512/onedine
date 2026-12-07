from django import forms
from .models import Order
import datetime
from django.core.exceptions import ValidationError
from  django.contrib.auth.models import User

class OrderSearchForm(forms.Form):
    SEARCH_CHOICES = [
        ('tableNumber', 'Table No'),
        ('orderStatus', 'Status'),
    ]

    search_by = forms.ChoiceField(
        choices=SEARCH_CHOICES, 
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    search_term = forms.CharField(
        max_length=100, 
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search Term'})
    )