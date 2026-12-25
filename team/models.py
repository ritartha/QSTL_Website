from django.db import models
from django.utils.text import slugify

from core.models import TimeStampedModel
from core.validators import image_extension_validator, validate_image_size


class TeamMember(TimeStampedModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True, max_length=170)
    designation = models.CharField(max_length=150)
    bio = models.TextField(blank=True)
    photo = models.ImageField(upload_to="team/", blank=True, validators=[image_extension_validator, validate_image_size])
    social_links = models.JSONField(default=dict, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "name"]

    def save(self, *args, **kwargs):
        self.slug = self.slug or slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
