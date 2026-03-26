from django.urls import path
from . import views

urlpatterns = [
    path('home/',                          views.homeview,               name='home'),
    path('admin/',                         views.admindashboardview,     name='admin_dashboard'),
    path('client/',                        views.clientdashboardview,    name='client_dashboard'),
    path('talent/',                        views.talentdashboardview,    name='talent_dashboard'),
    path('talent/edit/',                   views.talent_edit_profile,    name='talent_edit_profile'),
    path('talent/bookings/',               views.talent_manage_bookings, name='talent_manage_bookings'),
    path('talent/<int:talent_id>/',        views.talent_detail,          name='talent_detail'),
    path('talent/<int:talent_id>/book/',   views.book_talent,            name='book_talent'),
    path('booking/<int:booking_id>/done/', views.booking_confirmation,   name='booking_confirmation'),
    path('logout/',                        views.logoutview,             name='logout'),
     path('payment/verify/',                views.payment_verify,         name='payment_verify'),
]