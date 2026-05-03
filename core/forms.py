from django import forms
from .models import Item

class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ['title', 'description', 'category', 'location', 'date', 'image']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Enter item title'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Provide detailed description'}),
            'category': forms.Select(),
            'status': forms.Select(),
            'location': forms.TextInput(attrs={'placeholder': 'Where was it lost/found?'}),
            'date': forms.DateInput(attrs={'type': 'date'}),
        }
