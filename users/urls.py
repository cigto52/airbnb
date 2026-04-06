from django.urls import path
from . import views

urlpatterns = [
    # --- Home & Dashboard Views ---
    path('', views.home, name='home'),
    path('host/', views.host_dashboard, name='host_dashboard'),
    path('guest/', views.guest_dashboard, name='guest_dashboard'),
    path('profile/update/', views.update_profile, name='update_profile'),
    path('trips/history/', views.booking_history, name='booking_history'),

    # --- Listing Management (Host Actions) ---
    # One "editor" view handles both Add and Edit via different paths
    path('listing/add/', views.listing_editor, name='add_listing'), 
    path('listing/<int:pk>/edit/', views.listing_editor, name='listing_editor'), 
    path('listing/<int:pk>/delete/', views.delete_listing, name='delete_listing'),

    # --- Listing Views & Interaction (Guest Experience) ---
    path('listing/<int:pk>/', views.listing_detail, name='listing_detail'),
    path('toggle-wishlist/<int:pk>/', views.toggle_wishlist, name='toggle_wishlist'),
    path('booking/<int:booking_id>/review/', views.leave_review, name='leave_review'), # New Feature

    # --- Booking System ---
    path('listing/<int:pk>/book/', views.create_booking, name='create_booking'),
    path('booking/cancel/<int:booking_id>/', views.cancel_booking, name='cancel_booking'),
    path('booking/manage/<int:booking_id>/<str:action>/', views.manage_booking, name='manage_booking'),

    # --- Authentication ---
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # --- Admin & Role Management ---
    path('manage/', views.admin_management, name='admin_management'),
    path('manage/update/<int:user_id>/', views.update_user_role, name='update_user_role'),
]