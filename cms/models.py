from django.conf import settings
from django.db import models

from core.models import TimeStampedModel
from core.validators import image_extension_validator, validate_image_size

IMG = [image_extension_validator, validate_image_size]


class Page(TimeStampedModel):
    class Key(models.TextChoices):
        HOME = "home", "Home"
        ABOUT = "about", "About"
        SERVICES = "services", "Services"
        CONTACT = "contact", "Contact"
        PRIVACY = "privacy-policy", "Privacy policy"
        TERMS = "terms", "Terms and conditions"
        SHIPPING = "shipping-policy", "Shipping and delivery policy"
        REFUND = "refund-policy", "Refund and cancellation policy"

    key = models.CharField(max_length=30, choices=Key.choices, unique=True)
    title = models.CharField(max_length=200)
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)
    og_image = models.ImageField(upload_to="cms/og/", blank=True, validators=IMG)
    body = models.TextField(blank=True, help_text="Sanitised HTML for policy pages")

    def __str__(self):
        return self.title


class PageSection(TimeStampedModel):
    class Type(models.TextChoices):
        HERO = "hero", "Hero"
        INTRO = "intro", "Company introduction"
        FEATURED_PRODUCTS = "featured_products", "Featured products"
        PRODUCT_TIERS = "product_tiers", "Lite / Standard / Pro highlights"
        TECHNOLOGY = "technology", "Technology and innovation"
        WHY_CHOOSE = "why_choose", "Why choose QSTL"
        CAPABILITIES = "capabilities", "Engineering and automation"
        SERVICES_OVERVIEW = "services_overview", "Services overview"
        TEAM_PREVIEW = "team_preview", "Team preview"
        APPLICATIONS = "applications", "Research applications"
        TESTIMONIALS = "testimonials", "Testimonials"
        ANNOUNCEMENTS = "announcements", "Latest announcements"
        CTA = "cta", "Contact and enquiry CTA"
        TEXT = "text", "Rich text"
        CARDS = "cards", "Cards"
        STATS = "stats", "Statistics"

    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="sections")
    type = models.CharField(max_length=30, choices=Type.choices)
    heading = models.CharField(max_length=200, blank=True)
    subheading = models.CharField(max_length=300, blank=True)
    body = models.TextField(blank=True)
    image = models.ImageField(upload_to="cms/sections/", blank=True, validators=IMG)
    cta_text = models.CharField(max_length=60, blank=True)
    cta_link = models.CharField(max_length=300, blank=True)
    settings = models.JSONField(default=dict, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_enabled = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        indexes = [models.Index(fields=["page", "order"])]


class Banner(TimeStampedModel):
    placement = models.CharField(max_length=40, default="home_hero")
    headline = models.CharField(max_length=200, blank=True)
    image = models.ImageField(upload_to="cms/banners/", validators=IMG)
    link = models.CharField(max_length=300, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)


class SiteSettings(models.Model):
    """Singleton: contact details, social links, footer, logo, shipping and GST defaults."""

    site_name = models.CharField(max_length=100, default="Quanta Scientific TechnoLab")
    tagline = models.CharField(max_length=200, blank=True)
    logo = models.ImageField(upload_to="cms/", blank=True, validators=IMG)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    map_embed_url = models.URLField(blank=True)
    social_links = models.JSONField(default=dict, blank=True)
    footer_text = models.TextField(blank=True)
    company_state = models.CharField(max_length=100, default="Odisha")
    company_gstin = models.CharField(max_length=15, blank=True)
    shipping_flat_rate = models.DecimalField(max_digits=10, decimal_places=2, default=250)
    free_shipping_above = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    default_seo_title = models.CharField(max_length=70, blank=True)
    default_seo_description = models.CharField(max_length=170, blank=True)

    class Meta:
        verbose_name_plural = "site settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Testimonial(TimeStampedModel):
    author = models.CharField(max_length=120)
    organisation = models.CharField(max_length=200, blank=True)
    text = models.TextField()
    photo = models.ImageField(upload_to="cms/testimonials/", blank=True, validators=IMG)
    is_published = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "-created_at"]


class Announcement(TimeStampedModel):
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    link = models.CharField(max_length=300, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["-published_at", "-created_at"]


class MediaAsset(TimeStampedModel):
    file = models.FileField(upload_to="cms/media/", validators=[image_extension_validator, validate_image_size])
    alt_text = models.CharField(max_length=200, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
