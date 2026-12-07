from django import forms
from .models import Reservation
import datetime
from django.core.exceptions import ValidationError
from  django.contrib.auth.models import User

class ReservationForm(forms.ModelForm):
    reservationDate = forms.DateField(label='Reservation Date', widget=forms.TextInput(attrs={'type': 'date'}))
    reservationTime = forms.TimeField(label='Reservation Time', widget=forms.TextInput(attrs={'type': 'time'}))

    class Meta:
        model = Reservation
        fields = ['numberOfGuest', 'reservationDate', 'reservationTime']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.initial['reservationDate'] = self.instance.reservationDateTime.strftime('%Y-%m-%d')
            self.initial['reservationTime'] = self.instance.reservationDateTime.strftime('%H:%M:%S')
            self.initial['numberOfGuest'] = self.instance.numberOfGuest
        
    def clean(self):
        cleaned_data = super().clean()
        reservationDate = cleaned_data.get('reservationDate')
        reservationTime = cleaned_data.get('reservationTime')
        
        if reservationDate and reservationTime:
            reservationDateTime = datetime.datetime.combine(reservationDate, reservationTime)
            cleaned_data['reservationDateTime'] = reservationDateTime
            
        
        return cleaned_data
    def clean_reservationDate(self):
        reservationDate = self.cleaned_data.get('reservationDate')
        
        if reservationDate:
            if reservationDate < datetime.date.today():
                raise forms.ValidationError("Reservation date cannot be in the past.")
        
        return reservationDate

    def clean_reservationTime(self):
        reservationTime = self.cleaned_data.get('reservationTime')
        
        if not reservationTime:
            raise forms.ValidationError("Reservation time is required.")
        
        # Define valid reservation times
        start_time = datetime.time(9, 0)    # 9:00 AM
        end_time = datetime.time(14, 30)   # 2:30 PM

        # Calculate valid reservation times every 30 minutes
        valid_times = []
        current_time = start_time
        while current_time <= end_time:
            valid_times.append(current_time)
            current_time = (datetime.datetime.combine(datetime.date.today(), current_time) + datetime.timedelta(minutes=30)).time()

        # Check if the selected reservation time is valid
        if reservationTime not in valid_times:
            raise forms.ValidationError("Reservation time must be every 30 minutes from 9:00 AM to 2:30 PM.")

        return reservationTime
    
class ReservationSearchForm(forms.Form):
    SEARCH_CHOICES = [
        ('reservationDateTime', 'Reservation Date/Time'),
        ('reservationStatus', 'Reservation Status'),
        ('numberOfGuest', 'Number of Guests'),
        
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