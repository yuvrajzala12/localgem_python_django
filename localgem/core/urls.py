from django.contrib import admin
from django.urls import path,include
from . import views

urlpatterns = [
    path('signup/',views.usersignupview, name= 'signup'),
    path('login/',views.userloginview, name = 'login'),
     path('password-reset/',  views.password_reset_view,  name='password_reset'),
    path('password-reset/done/', views.password_reset_done_view, name='password_reset_done'),
]
   
