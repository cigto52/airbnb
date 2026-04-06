from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Listing # Added Listing import

class CustomUserAdmin(UserAdmin):
    model = User
    # Updated fieldsets to include your specific role fields and profile photo
    fieldsets = UserAdmin.fieldsets + (
        ('Role & Profile', {'fields': ('is_host', 'is_guest', 'profile_photo')}),
    )
    # Updated to show is_host and is_guest in the admin table
    list_display = ['username', 'email', 'is_host', 'is_guest', 'is_staff']
    # Updated filters to work with your boolean fields
    list_filter = ['is_host', 'is_guest', 'is_staff', 'is_superuser']

# Registering your models
admin.site.register(User, CustomUserAdmin)
admin.site.register(Listing)