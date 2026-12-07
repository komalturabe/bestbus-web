from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.search_buses, name='search_buses'),
    path('checkout/', views.checkout_page, name='checkout'),
    path('ticket/<str:pnr>/', views.ticket_detail, name='ticket_detail'),
    path('manage-booking/', views.manage_booking, name='manage_booking'),
    path('trains/', views.trains_page, name='trains'),
    path('cabs/', views.cabs_page, name='cabs'),
    path('owner-admin/', views.owner_admin_dashboard, name='owner_admin'),
    path('owner-admin/login/', views.owner_admin_login, name='owner_admin_login'),
    path('owner-admin/update-account/', views.owner_update_account, name='owner_update_account'),
    path('owner-admin/export-csv/', views.owner_export_payments_csv, name='owner_export_payments_csv'),

    # REST APIs
    path('api/cities/', views.api_cities, name='api_cities'),
    path('api/buses/<int:bus_id>/seats/', views.api_bus_seats, name='api_bus_seats'),
    path('api/promo/validate/', views.api_validate_promo, name='api_validate_promo'),
    path('api/bookings/create/', views.api_create_booking, name='api_create_booking'),
    path('api/bookings/<str:pnr>/cancel/', views.api_cancel_booking, name='api_cancel_booking'),
    path('api/bookings/<str:pnr>/reschedule/', views.api_reschedule_booking, name='api_reschedule_booking'),
    path('api/owner/payments/', views.api_owner_payments, name='api_owner_payments'),
    path('api/auth/register/', views.api_auth_register, name='api_auth_register'),
    path('api/auth/login/', views.api_auth_login, name='api_auth_login'),
    path('api/auth/logout/', views.api_auth_logout, name='api_auth_logout'),
]
