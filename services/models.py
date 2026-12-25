from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.text import slugify

from core.models import MONEY, TimeStampedModel
from core.validators import image_extension_validator, validate_image_size, validate_phone


class Service(TimeStampedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=220)
    summary = models.CharField(max_length=300, blank=True)
    content = models.TextField(blank=True)
    icon = models.CharField(max_length=60, blank=True)
    image = models.ImageField(upload_to="services/", blank=True, validators=[image_extension_validator, validate_image_size])
    starting_price = models.DecimalField(**MONEY, null=True, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "title"]
        constraints = [
            models.CheckConstraint(
                condition=Q(starting_price__isnull=True) | Q(starting_price__gte=0), name="service_price_gte_0"
            )
        ]

    def save(self, *args, **kwargs):
        self.slug = self.slug or slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ServiceBooking(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="bookings")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="service_bookings")
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True, validators=[validate_phone])
    organisation = models.CharField(max_length=200, blank=True)
    requested_date = models.DateField(null=True, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)
    admin_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
