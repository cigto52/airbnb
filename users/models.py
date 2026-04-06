import os
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_file_extension(value):
    ext = os.path.splitext(value.name)[1]
    valid_extensions = ['.jpg', '.jpeg', '.png', '.webp']
    if not ext.lower() in valid_extensions:
        raise ValidationError(f'Unsupported file extension: {ext}. Use JPG, JPEG, PNG, or WebP.')


# ================= USER =================
class User(AbstractUser):
    is_host = models.BooleanField(default=False)
    is_guest = models.BooleanField(default=True)

    profile_photo = models.ImageField(
        upload_to='profiles/',
        null=True,
        blank=True,
        validators=[validate_file_extension]
    )

    def __str__(self):
        return self.username


# ================= LISTING =================
class Listing(models.Model):
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name='listings')

    title = models.CharField(max_length=200)
    description = models.TextField()

    price = models.DecimalField(max_digits=10, decimal_places=2)

    country = models.CharField(max_length=100)
    city = models.CharField(max_length=100)

    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def average_rating(self):
        reviews = self.reviews.all()
        if reviews.exists():
            return round(sum(r.rating for r in reviews) / reviews.count(), 1)
        return 0

    def __str__(self):
        return self.title


# ================= LISTING IMAGE =================
class ListingImage(models.Model):
    listing = models.ForeignKey(Listing, related_name='images', on_delete=models.CASCADE)

    image = models.ImageField(
        upload_to='listings/gallery/',
        validators=[validate_file_extension]
    )


# ================= BOOKING =================
class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected')
    ]

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='bookings')
    guest = models.ForeignKey(User, on_delete=models.CASCADE, related_name='my_trips')

    check_in = models.DateField()
    check_out = models.DateField()

    total_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    created_at = models.DateTimeField(auto_now_add=True)

    # ✅ VALIDATION (VERY IMPORTANT)
    def clean(self):
        if self.check_in >= self.check_out:
            raise ValidationError("Check-out must be after check-in")

        if self.check_in < timezone.now().date():
            raise ValidationError("Check-in cannot be in the past")

        # ✅ Prevent double booking
        overlapping = Booking.objects.filter(
            listing=self.listing,
            check_out__gt=self.check_in,
            check_in__lt=self.check_out,
            status='accepted'
        ).exclude(id=self.id)

        if overlapping.exists():
            raise ValidationError("This listing is already booked for these dates")

    # ✅ AUTO PRICE CALCULATION
    def save(self, *args, **kwargs):
        nights = (self.check_out - self.check_in).days
        self.total_price = nights * self.listing.price
        self.full_clean()  # run validation
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.guest} - {self.listing}"


# ================= WISHLIST =================
class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'listing')


# ================= REVIEW =================
class Review(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='reviews')
    guest = models.ForeignKey(User, on_delete=models.CASCADE)

    rating = models.IntegerField(default=5)
    comment = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    # ✅ VALIDATE RATING
    def clean(self):
        if self.rating < 1 or self.rating > 5:
            raise ValidationError("Rating must be between 1 and 5")

    def __str__(self):
        return f"{self.listing} - {self.rating}"