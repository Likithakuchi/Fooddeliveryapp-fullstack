from django.urls import path
from . import views

urlpatterns = [
    # Module 1 – Customer Management
    path('customers/add/', views.add_customer, name='add_customer'),
    path('customers/', views.get_customers, name='get_customers'),
    path('customers/update/<str:id>/', views.update_customer, name='update_customer'),
    path('customers/delete/<str:id>/', views.delete_customer, name='delete_customer'),
    path('customers/login/', views.customer_login, name='customer_login'),

    # Module 2 – Restaurant Management
    path('restaurants/add/', views.add_restaurant, name='add_restaurant'),
    path('restaurants/', views.get_restaurants, name='get_restaurants'),
    path('restaurants/update/<str:id>/', views.update_restaurant, name='update_restaurant'),
    path('restaurants/delete/<str:id>/', views.delete_restaurant, name='delete_restaurant'),

    # Module 3 – Food Menu Management
    path('foods/add/', views.add_food, name='add_food'),
    path('foods/', views.get_foods, name='get_foods'),
    path('foods/update/<str:id>/', views.update_food, name='update_food'),
    path('foods/delete/<str:id>/', views.delete_food, name='delete_food'),

    # Module 4 – Cart Management
    path('cart/add/', views.add_cart, name='add_cart'),
    path('cart/', views.get_cart, name='get_cart'),
    path('cart/update/<str:id>/', views.update_cart, name='update_cart'),
    path('cart/delete/<str:id>/', views.delete_cart, name='delete_cart'),

    # Module 5 – Order Management
    path('orders/add/', views.add_order, name='add_order'),
    path('orders/', views.get_orders, name='get_orders'),
    path('orders/update/<str:id>/', views.update_order, name='update_order'),
    path('orders/delete/<str:id>/', views.delete_order, name='delete_order'),
]
