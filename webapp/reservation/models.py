from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator 
from users.models import User

# Create your models here.
class Reservation(models.Model):
    reservationId = models.AutoField(primary_key=True)
    reservationDateTime = models.DateTimeField()
    reservationStatus = models.TextField(default="Reserved")
    numberOfGuest = models.PositiveIntegerField(default = 1,validators=[MinValueValidator(1), MaxValueValidator(4)])
    userId = models.ForeignKey(User, on_delete=models.CASCADE, db_column='userId')

    class Meta:
        db_table = 'Reservation'  # Specify the exact table name
        
        
class ReservationLog(models.Model):
    reservationLogId = models.AutoField(primary_key=True)
    tableNumber = models.IntegerField(default = 1)
    reservationId = models.ForeignKey(Reservation, on_delete=models.CASCADE, db_column='reservationId')
    checkedInBy = models.ForeignKey(User, on_delete=models.CASCADE, db_column='checkedInBy')
    class Meta:
        db_table = 'ReservationLog'
    