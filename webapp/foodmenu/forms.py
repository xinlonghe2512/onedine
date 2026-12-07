from django import forms
from .models import FoodMenu
import decimal
import magic
from PIL import Image

class FoodEditForm(forms.ModelForm):
    class Meta:
        model = FoodMenu
        fields = ['foodItemName', 'foodItemDescription', 'foodItemAllergenInfo', 'foodItemCategory', 'foodItemCost']
        widgets = {
            'foodItemImage': forms.FileInput(attrs={'accept': 'image/*'})
        }

    foodItemImage = forms.FileField(required=False)

    def __init__(self, *args, **kwargs):
        instance = kwargs.get('instance')
        super().__init__(*args, **kwargs)
        self.instance = instance

    def clean(self):
        cleaned_data = super().clean()
        foodItemName = cleaned_data.get('foodItemName')
        foodItemDescription = cleaned_data.get('foodItemDescription')
        foodItemAllergenInfo = cleaned_data.get('foodItemAllergenInfo')
        foodItemCategory = cleaned_data.get('foodItemCategory')
        
        if foodItemName and len(foodItemName) > 100:
            self.add_error('foodItemName', 'Maximum of 100 characters only')
        if foodItemDescription and len(foodItemDescription) > 255:
            self.add_error('foodItemDescription', 'Maximum of 255 characters only')
        if foodItemAllergenInfo and len(foodItemAllergenInfo) > 255:
            self.add_error('foodItemAllergenInfo', 'Maximum of 255 characters only')
        if foodItemCategory and len(foodItemCategory) > 16:
            self.add_error('foodItemCategory', 'Maximum of 16 characters only')

        return cleaned_data

    def clean_foodItemCost(self):
        foodItemCost = self.cleaned_data.get('foodItemCost')
        if foodItemCost is not None:
            if foodItemCost <= 0:
                raise forms.ValidationError('Cost must be a positive value')
            # Checking the number of digits before the decimal point
            if foodItemCost.quantize(decimal.Decimal('0.01')).as_tuple().exponent < -2:
                raise forms.ValidationError('Cost can only have up to two decimal places')
            # Checking the number of digits in the integer part
            if len(str(foodItemCost).split('.')[0]) > 3:
                raise forms.ValidationError('Cost can only have up to 5 digits in total, including decimal places')
        return foodItemCost

    def clean_foodItemImage(self):
        foodItemImage = self.cleaned_data.get('foodItemImage')
        
        if foodItemImage:
            # Check file size
            if foodItemImage.size > 5 * 1024 * 1024:  # 5MB limit
                raise forms.ValidationError('Image file size must be under 5MB')

            # Check file type using magic library
            mime = magic.Magic(mime=True)
            file_type = mime.from_buffer(foodItemImage.read(1024))  # Read first 1024 bytes
            if not file_type.startswith('image'):
                raise forms.ValidationError('File is not an image.')

            # Reset file pointer to start for further processing
            foodItemImage.seek(0)
        
        # Perform additional validation using Pillow
            try:
                img = Image.open(foodItemImage)
                img.verify()  # Verify that it is, in fact, an image
            except (IOError, SyntaxError) as e:
                raise forms.ValidationError('Invalid image file.')

            # Reset file pointer again after Pillow verification
            foodItemImage.seek(0)

        return foodItemImage

class FoodForm(forms.ModelForm):
    class Meta:
        model = FoodMenu
        fields = ['foodItemName', 'foodItemDescription', 'foodItemAllergenInfo', 'foodItemCategory', 'foodItemCost']
        widgets = {
            'foodItemImage': forms.FileInput(attrs={'accept': 'image/*'})
        }

    foodItemImage = forms.FileField(required=False)

    def clean(self):
        
        cleaned_data = super(FoodForm, self).clean()
        foodItemName = cleaned_data.get('foodItemName')
        foodItemDescription = cleaned_data.get('foodItemDescription')
        foodItemAllergenInfo = cleaned_data.get('foodItemAllergenInfo')
        foodItemCategory = cleaned_data.get('foodItemCategory')
        if len(foodItemName) > 100:
            self.errors['foodItemName'] = self.error_class(['Maximum of 100 characters only'])
        if len(foodItemDescription) > 255:
            self.errors['foodItemDescription'] = self.error_class(['Maximum of 255 characters only'])
        if len(foodItemAllergenInfo) > 255:
            self.errors['foodItemAllergenInfo'] = self.error_class(['Maximum of 255 characters only'])
        if len(foodItemCategory) > 16:
            self.errors['foodItemCategory'] = self.error_class(['Maximum of 16 characters only'])

    def clean_foodItemCost(self):
        foodItemCost = self.cleaned_data.get('foodItemCost')
        if foodItemCost is not None:
            if foodItemCost <= 0:
                raise forms.ValidationError('Cost must be a positive value')
            # Checking the number of digits before the decimal point
            if foodItemCost.quantize(decimal.Decimal('0.01')).as_tuple().exponent < -2:
                raise forms.ValidationError('Cost can only have up to two decimal places')
            # Checking the number of digits in the integer part
            if len(str(foodItemCost).split('.')[0]) > 3:
                raise forms.ValidationError('Cost can only have up to 5 digits in total, including decimal places')
        return foodItemCost

    # def clean_foodItemCategory(self):
    #     foodItemCategory = self.cleaned_data.get('foodItemCategory')
    #     valid_categories = ['starter', 'main', 'dessert', 'drink']
    #     if foodItemCategory not in valid_categories:
    #         raise forms.ValidationError(f'Category must be one of {", ".join(valid_categories)}')
    #     return foodItemCategory

    def clean_foodItemImage(self):
        foodItemImage = self.cleaned_data.get('foodItemImage')
        
        if foodItemImage:
            # Check file size
            if foodItemImage.size > 5 * 1024 * 1024:  # 5MB limit
                raise forms.ValidationError('Image file size must be under 5MB')

            # Check file type using magic library
            mime = magic.Magic(mime=True)
            file_type = mime.from_buffer(foodItemImage.read(1024))  # Read first 1024 bytes
            if not file_type.startswith('image'):
                raise forms.ValidationError('File is not an image.')

            # Reset file pointer to start for further processing
            foodItemImage.seek(0)
        
        # Perform additional validation using Pillow
            try:
                img = Image.open(foodItemImage)
                img.verify()  # Verify that it is, in fact, an image
            except (IOError, SyntaxError) as e:
                raise forms.ValidationError('Invalid image file.')

            # Reset file pointer again after Pillow verification
            foodItemImage.seek(0)

        return foodItemImage
