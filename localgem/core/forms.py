from django.contrib.auth.forms import UserCreationForm
from .models import user
from django import forms

class usersignupform(UserCreationForm):
 
    class Meta:
        model  = user
        fields = ['email', 'role', 'firstname', 'lastname', 'gender', 'password1', 'password2']
        widgets = {
            'gender': forms.RadioSelect(),
        }
 
         
class userloginform(forms.Form):
    email = forms.EmailField()  
    password = forms.CharField(widget=forms.PasswordInput())      
