from django.urls import path
from . import views

app_name = 'bookings'
urlpatterns = [
    path('', views.booking_list, name='list'),
    path('statistics/', views.statistics, name='statistics'),
    path('<int:pk>/', views.booking_detail, name='detail'),
]
