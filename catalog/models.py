from django.db import models
from django.db.models import F, Q
from django.utils.text import slugify

from core.models import MONEY, TimeStampedModel
from core.validators import (
    datasheet_extension_validator,
    image_extension_validator,
    validate_doc_size,
    validate_image_size,
)


class Category(TimeStampedModel):
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True, max_length=140)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", blank=True, validators=[image_extension_validator, validate_image_size])
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["order", "name"]

    def save(self, *args, **kwargs):
        self.slug = self.slug or slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(TimeStampedModel):
    class PurchaseMode(models.TextChoices):
        DIRECT = "direct", "Direct purchase"
        RFQ = "rfq", "Request for quotation"

    class Availability(models.TextChoices):
        IN_STOCK = "in_stock", "In stock"
        MADE_TO_ORDER = "made_to_order", "Made to order"
        OUT_OF_STOCK = "out_of_stock", "Out of stock"
        COMING_SOON = "coming_soon", "Coming soon"

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=220)
    sku = models.CharField(max_length=60, unique=True)
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    specifications = models.JSONField(default=dict, blank=True)
    purchase_mode = models.CharField(max_length=10, choices=PurchaseMode.choices, default=PurchaseMode.DIRECT)
    base_price = models.DecimalField(**MONEY, null=True, blank=True)
    discount_price = models.DecimalField(**MONEY, null=True, blank=True)
    hsn_code = models.CharField(max_length=10, blank=True)
    gst_rate = models.DecimalField(max_digits=4, decimal_places=2, default=18)
    stock = models.PositiveIntegerField(default=0)
    availability = models.CharField(max_length=20, choices=Availability.choices, default=Availability.IN_STOCK)
    delivery_estimate = models.CharField(max_length=100, blank=True)
    warranty = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    related = models.ManyToManyField("self", blank=True, symmetrical=False)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "is_published", "base_price"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(base_price__isnull=True) | Q(base_price__gte=0), name="product_price_gte_0"),
            models.CheckConstraint(
                condition=Q(discount_price__isnull=True) | (Q(base_price__isnull=False) & Q(discount_price__lt=F("base_price"))),
                name="product_discount_lt_base",
            ),
            models.CheckConstraint(
                condition=Q(purchase_mode="rfq") | Q(base_price__isnull=False), name="direct_product_requires_price"
            ),
        ]

    def save(self, *args, **kwargs):
        self.slug = self.slug or slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def effective_price(self):
        return self.discount_price if self.discount_price is not None else self.base_price

    def __str__(self):
        return f"{self.sku} {self.name}"


class ProductImage(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/", validators=[image_extension_validator, validate_image_size])
    alt_text = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["product"], condition=Q(is_primary=True), name="one_primary_image_per_product")
        ]


class ProductVariant(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    sku = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    options = models.JSONField(default=dict, blank=True)
    price_override = models.DecimalField(**MONEY, null=True, blank=True)
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(price_override__isnull=True) | Q(price_override__gte=0), name="variant_price_gte_0"
            )
        ]

    @property
    def effective_price(self):
        return self.price_override if self.price_override is not None else self.product.effective_price


class ProductDocument(TimeStampedModel):
    """Datasheets and manuals. Stored privately and downloaded through an authenticated endpoint."""

    class Kind(models.TextChoices):
        DATASHEET = "datasheet", "Datasheet"
        MANUAL = "manual", "Manual"

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.DATASHEET)
    file = models.FileField(upload_to="private/datasheets/", validators=[datasheet_extension_validator, validate_doc_size])
