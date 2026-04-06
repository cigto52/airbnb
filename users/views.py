from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q, Sum
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import datetime, timedelta

from .models import Listing, User, ListingImage, Booking, Wishlist, Review
from .forms import CustomRegisterForm, CustomLoginForm

# ================= HOME =================
def home(request):
    listings = Listing.objects.all().prefetch_related('images')
    
    city_query = request.GET.get('city')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')

    if city_query:
        listings = listings.filter(
            Q(city__icontains=city_query) | 
            Q(country__icontains=city_query) |
            Q(title__icontains=city_query)
        )
    if min_price:
        listings = listings.filter(price__gte=min_price)
    if max_price:
        listings = listings.filter(price__lte=max_price)

    return render(request, 'users/home.html', {'listings': listings})

# ================= AUTH =================
def register_view(request):
    form = CustomRegisterForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('host_dashboard' if user.is_host else 'guest_dashboard')
    return render(request, 'users/register.html', {'form': form})

def login_view(request):
    form = CustomLoginForm(data=request.POST or None)
    if form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect('host_dashboard' if user.is_host else 'guest_dashboard')
    return render(request, 'users/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('home')

# ================= DASHBOARDS =================
from django.utils import timezone

from django.db.models import Q

@login_required
def guest_dashboard(request):
    listings = Listing.objects.all().prefetch_related('images')

    city = request.GET.get('city')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')

    if city:
        listings = listings.filter(
            Q(city__icontains=city) |
            Q(country__icontains=city) |
            Q(title__icontains=city)
        )

    if min_price:
        listings = listings.filter(price__gte=min_price)

    if max_price:
        listings = listings.filter(price__lte=max_price)

    bookings = Booking.objects.filter(guest=request.user).order_by('-created_at')
    past_bookings = bookings.filter(check_out__lt=timezone.now())

    wishlist = Wishlist.objects.filter(user=request.user)

    total_spent = bookings.filter(status='accepted').aggregate(
        Sum('total_price')
    )['total_price__sum'] or 0

    return render(request, 'users/guest_dashboard.html', {
        'listings': listings,
        'bookings': bookings,
        'past_bookings': past_bookings,
        'wishlist': wishlist,
        'total_spent': total_spent
    })
    query = request.GET.get('location')

    listings = Listing.objects.all().prefetch_related('images')

    # 🔥 SEARCH FILTER
    if query:
        listings = listings.filter(
            Q(city__icontains=query) |
            Q(country__icontains=query) |
            Q(title__icontains=query)
        )

    bookings = Booking.objects.filter(guest=request.user)
    past_bookings = bookings.filter(check_out__lt=timezone.now())

    total_spent = bookings.filter(status='accepted').aggregate(
        Sum('total_price')
    )['total_price__sum'] or 0

    return render(request, 'users/guest_dashboard.html', {
        'listings': listings,
        'bookings': bookings,
        'past_bookings': past_bookings,
        'total_spent': total_spent,
        'query': query
    })
    # 🔥 ALL listings (for browsing like homepage)
    listings = Listing.objects.all().prefetch_related('images')

    # bookings
    bookings = Booking.objects.filter(guest=request.user).order_by('-created_at')

    # trip history (past only)
    past_bookings = bookings.filter(check_out__lt=timezone.now())

    total_spent = bookings.filter(status='accepted').aggregate(
        Sum('total_price')
    )['total_price__sum'] or 0

    wishlist = Wishlist.objects.filter(user=request.user)

    return render(request, 'users/guest_dashboard.html', {
        'listings': listings,
        'bookings': bookings,
        'past_bookings': past_bookings,
        'wishlist': wishlist,
        'total_spent': total_spent
    })

@login_required
def host_dashboard(request):
    if not request.user.is_host:
        return redirect('guest_dashboard')

    listings = Listing.objects.filter(host=request.user)
    bookings = Booking.objects.filter(listing__host=request.user).order_by('-created_at')
    total_earnings = bookings.filter(status='accepted').aggregate(Sum('total_price'))['total_price__sum'] or 0

    return render(request, 'users/host_dashboard.html', {
        'listings': listings,
        'host_bookings': bookings,
        'total_earnings': total_earnings
    })

# ================= LISTINGS =================
@login_required
def listing_editor(request, pk=None):
    listing = get_object_or_404(Listing, pk=pk, host=request.user) if pk else None
    if request.method == "POST":
        title = request.POST.get('title')
        description = request.POST.get('description')
        price = request.POST.get('price')
        city = request.POST.get('city')
        country = request.POST.get('country')

        if listing:
            listing.title = title
            listing.description = description
            listing.price = price
            listing.city = city
            listing.country = country
            listing.save()
            messages.success(request, "Listing updated!")
        else:
            listing = Listing.objects.create(
                host=request.user, title=title, description=description,
                price=price, city=city, country=country
            )
            messages.success(request, "Listing created!")

        files = request.FILES.getlist('images')
        for f in files:
            ListingImage.objects.create(listing=listing, image=f)

        return redirect('host_dashboard')

    return render(request, 'users/listing_editor.html', {'listing': listing})

@login_required
def delete_listing(request, pk):
    listing = get_object_or_404(Listing, pk=pk, host=request.user)
    if request.method == 'POST':
        listing.delete()
        messages.success(request, "Listing deleted successfully")
    return redirect('host_dashboard')

def listing_detail(request, pk):
    listing = get_object_or_404(Listing.objects.prefetch_related('images', 'reviews'), pk=pk)
    reviews = listing.reviews.all().order_by('-created_at')
    
    is_favorite = False
    if request.user.is_authenticated:
        is_favorite = Wishlist.objects.filter(user=request.user, listing=listing).exists()
        
    return render(request, 'users/listing_detail.html', {
        'listing': listing,
        'reviews': reviews,
        'is_favorite': is_favorite
    })

@login_required
def toggle_wishlist(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    obj, created = Wishlist.objects.get_or_create(user=request.user, listing=listing)
    if not created:
        obj.delete()
    return redirect(request.META.get('HTTP_REFERER', 'home'))

# ================= BOOKING LOGIC =================
@login_required
def create_booking(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    
    if listing.host == request.user:
        messages.error(request, "You cannot book your own listing!")
        return redirect('listing_detail', pk=pk)

    if request.method == 'POST':
        try:
            check_in = datetime.strptime(request.POST.get('check_in'), '%Y-%m-%d').date()
            check_out = datetime.strptime(request.POST.get('check_out'), '%Y-%m-%d').date()
            
            booking = Booking(
                listing=listing, 
                guest=request.user, 
                check_in=check_in, 
                check_out=check_out
            )
            # This triggers validation in models.py (e.g., date overlap checks)
            booking.full_clean() 
            booking.save() 
            
            messages.success(request, f"Booking request sent to {listing.host.username}!")
            return redirect('guest_dashboard')

        except ValidationError as e:
            # Displays the specific error from your model clean() method
            if hasattr(e, 'message_dict'):
                for field, errors in e.message_dict.items():
                    for error in errors:
                        messages.error(request, error)
            else:
                for error in e.messages:
                    messages.error(request, error)
        except Exception:
            messages.error(request, "An unexpected error occurred. Please check your dates.")
            
    return redirect('listing_detail', pk=pk)

@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, guest=request.user)
    if booking.status == 'pending':
        booking.delete()
        messages.success(request, "Booking cancelled successfully.")
    else:
        messages.error(request, "You can only cancel pending requests.")
    return redirect('guest_dashboard')

@login_required
def manage_booking(request, booking_id, action):
    booking = get_object_or_404(Booking, id=booking_id, listing__host=request.user)
    
    if action == 'accept':
        booking.status = 'accepted'
    elif action == 'reject':
        booking.status = 'rejected'
    
    try:
        # We use a standard save here. 
        # If your model's save() calls full_clean(), the try/except will catch the "Past Date" error.
        booking.save()
        messages.success(request, f"Booking {action}ed successfully!")
    except ValidationError as e:
        # This catches the 'Check-in cannot be in the past' error
        if hasattr(e, 'message_dict'):
            for field, errors in e.message_dict.items():
                for error in errors:
                    messages.error(request, f"Error: {error}")
        else:
            for error in e.messages:
                messages.error(request, f"Error: {error}")
    except Exception as e:
        messages.error(request, "An unexpected error occurred while updating the booking.")

    return redirect('host_dashboard')
    booking = get_object_or_404(Booking, id=booking_id, listing__host=request.user)
    if action == 'accept':
        booking.status = 'accepted'
        messages.success(request, "Booking accepted!")
    elif action == 'reject':
        booking.status = 'rejected'
        messages.success(request, "Booking rejected.")
    booking.save()
    return redirect('host_dashboard')

# ================= PROFILE & REVIEWS =================
@login_required
def update_profile(request):
    if request.method == 'POST':
        request.user.username = request.POST.get('username')
        request.user.save()
        messages.success(request, "Profile updated!")
        return redirect('guest_dashboard')
    return render(request, 'users/update_profile.html')

@login_required
def leave_review(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, guest=request.user)
    
    if request.method == 'POST':
        rating = int(request.POST.get('rating'))
        comment = request.POST.get('comment')
        
        if booking.status != 'accepted':
            messages.error(request, "You can only review accepted bookings.")
            return redirect('guest_dashboard')
            
        Review.objects.create(
            listing=booking.listing, 
            guest=request.user, 
            rating=rating, 
            comment=comment
        )
        messages.success(request, "Thank you for your review!")
        return redirect('guest_dashboard')
        
    return render(request, 'users/leave_review.html', {'booking': booking})

# ================= ADMIN =================
def is_admin(user):
    return user.is_superuser

@login_required
@user_passes_test(is_admin)
def admin_management(request):
    query = request.GET.get('search_user') # Get the search term
    users = User.objects.all().order_by('-id')
    
    if query:
        users = users.filter(
            Q(username__icontains=query) | 
            Q(email__icontains=query)
        )
        
    return render(request, 'users/admin_management.html', {'users': users})
    users = User.objects.all().order_by('-id')
    return render(request, 'users/admin_management.html', {'users': users})

@login_required
@user_passes_test(is_admin)
def update_user_role(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        role = request.POST.get('user_type') # Changed from 'role' to match HTML
        action = request.POST.get('action')

        # Handle Role Change
        if role:
            user.is_host = (role == 'host')
            messages.success(request, f"{user.username}'s role updated to {role}")
        
        # Handle Activation Toggle
        if action == 'toggle_active':
            user.is_active = not user.is_active
            status = "activated" if user.is_active else "deactivated"
            messages.success(request, f"User {user.username} {status}!")

        user.save()
    return redirect('admin_management')
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        role = request.POST.get('role')
        user.is_host = (role == 'host')
        user.save()
        messages.success(request, f"{user.username}'s role updated to {role}")
    return redirect('admin_management')

@login_required
def booking_history(request):
    bookings = Booking.objects.filter(guest=request.user).order_by('-created_at')
    total_spent = bookings.filter(status='accepted').aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    return render(request, 'users/booking_history.html', {
        'bookings': bookings,
        'total_spent': total_spent
    })