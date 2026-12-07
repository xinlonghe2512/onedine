from django.db import models
from foodmenu.models import FoodMenu
from reservation.models import Reservation

class Order(models.Model):
    orderId = models.AutoField(primary_key=True)
    orderNumber = models.CharField(max_length=255)
    orderQuantity = models.PositiveIntegerField(default=1)
    orderTimestamp = models.DateTimeField(auto_now_add=True)
    orderStatus = models.CharField(max_length=16)
    reservationId = models.ForeignKey(Reservation, on_delete=models.CASCADE, db_column='reservationId')
    foodItemId = models.ForeignKey(FoodMenu, on_delete=models.CASCADE, db_column='foodItemId')

    class Meta:
        db_table = 'Order'
        
    def save(self, *args, **kwargs):
        if not self.orderNumber:
            # If orderNumber is not set, find the next order number for this reservationId
            last_order = Order.objects.filter(reservationId=self.reservationId).order_by('orderNumber').last()
            if last_order:
                self.orderNumber = int(last_order.orderNumber) + 1
            else:
                self.orderNumber = 1
                
        super(Order, self).save(*args, **kwargs)