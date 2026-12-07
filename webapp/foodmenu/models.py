

# Create your models here.
from django.db import models



# Create your models here.
class FoodMenu(models.Model):
    foodItemId = models.AutoField(primary_key=True)
    foodItemName = models.CharField(max_length=100)
    foodItemDescription = models.TextField(max_length=255)
    foodItemAllergenInfo = models.TextField(max_length=255)
    foodItemCategory = models.CharField(max_length=16)
    foodItemCost = models.DecimalField(max_digits=5, decimal_places=2)
    foodItemImage = models.BinaryField()  # This field will store the base64-encoded image

    def __str__(self):
        return self.foodItemName
    class Meta:
        db_table = 'FoodMenu'  # Specify the exact table name
        
class FoodItemLog(models.Model):
    foodItemLogId = models.AutoField(primary_key=True)
    logDescription = models.TextField()
    foodItemId = models.ForeignKey(FoodMenu,on_delete=models.CASCADE,db_column="foodItemId")
    actionBy = models.IntegerField()
    class Meta:
        db_table = 'FoodItemLogs'
    