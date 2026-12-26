"""Superuser management API generated from the Django admin registry.

Forms, inlines, search, actions and permissions all come from each app's ModelAdmin,
so a model registered in admin.py appears on the website's Settings page automatically.
"""
import datetime

from django import forms
from django.contrib import admin
from django.contrib.admin.utils import get_deleted_objects, label_for_field, lookup_field
from django.contrib.auth.forms import SetPasswordForm
from django.core.paginator import Paginator
from django.db import IntegrityError, models, transaction
from django.db.models.fields.files import FieldFile
from django.urls import path
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import CustomerProfile, User
from accounts.services import revoke_all_tokens
from analytics.services import log_activity
from core.permissions import IsSuperUser

HIDDEN_APPS = {"token_blacklist"}  # raw JWTs must never leave the server
MAX_CHOICES = 500


def display(value):
    if value is None or value == "":
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, datetime.datetime):
        return timezone.localtime(value).strftime("%d %b %Y, %H:%M")
    if isinstance(value, models.Manager):
        return ", ".join(str(o) for o in value.all()) or "—"
    if isinstance(value, FieldFile):
        return value.name
    return str(value)


def column(name, obj, model_admin):
    try:
        field, _, value = lookup_field(name, obj, model_admin)
    except (AttributeError, ValueError, models.ObjectDoesNotExist):
        return "—"
    if field is not None and getattr(field, "flatchoices", None):
        value = dict(field.flatchoices).get(value, value)
    return display(value)


def describe(form, name):
    """One form input, named exactly as Django expects it back."""
    bound = form[name]
    field = bound.field
    info = {
        "key": name, "name": bound.html_name, "label": str(bound.label), "help": str(field.help_text or ""),
        "required": field.required and not field.disabled, "disabled": field.disabled, "type": "text",
    }
    value = bound.value()
    if isinstance(field, forms.SplitDateTimeField):
        info["type"] = "datetime"
        if isinstance(value, datetime.datetime):
            value = (timezone.localtime(value) if timezone.is_aware(value) else value).strftime("%Y-%m-%dT%H:%M:%S")
        else:
            value = ""
    else:
        value = field.prepare_value(value)
        if isinstance(field, forms.FileField):
            info["type"] = "file"
            value = value.url if value else ""
        elif isinstance(field, forms.BooleanField):
            info["type"] = "checkbox"
            value = bool(value)
        elif isinstance(field, forms.ModelChoiceField) and field.queryset.count() > MAX_CHOICES:
            info.update(type="text", help="Enter the record ID (comma separated if several).")
        elif isinstance(field, forms.ChoiceField):
            info["type"] = "multiselect" if isinstance(field, forms.MultipleChoiceField) else "select"
            info["choices"] = [[str(k), str(v)] for k, v in field.choices]
        elif isinstance(field, forms.DateField):
            info["type"] = "date"
        elif isinstance(field.widget, forms.Textarea):
            info["type"] = "textarea"
        elif isinstance(field.widget, forms.PasswordInput):
            info["type"] = "password"
        elif isinstance(field, forms.IntegerField) or isinstance(field, forms.DecimalField):
            info["type"] = "number"
        elif isinstance(field, forms.EmailField):
            info["type"] = "email"
    if bound.is_hidden:
        info["type"] = "hidden"
    if isinstance(value, (list, tuple)):
        value = [str(v) for v in value]
    elif not isinstance(value, bool):
        value = "" if value is None else str(value)
    info["value"] = value
    return info


class ConsoleView(APIView):
    permission_classes = [IsSuperUser]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def admin_for(self, app, model):
        for cls, model_admin in admin.site._registry.items():
            if (cls._meta.app_label, cls._meta.model_name) == (app, model) and app not in HIDDEN_APPS:
                # ModelAdmin expects a plain HttpRequest carrying the signed-in user.
                request = self.request._request
                request.user = self.request.user
                return cls, model_admin, request
        raise NotFound("Unknown section.")

    def object_for(self, model_admin, request, pk):
        obj = model_admin.get_object(request, pk)
        if obj is None:
            raise NotFound("That record no longer exists.")
        return obj


class IndexView(ConsoleView):
    def get(self, request):
        rows = []
        for cls, model_admin in admin.site._registry.items():
            meta = cls._meta
            if meta.app_label in HIDDEN_APPS:
                continue
            rows.append({
                "app": meta.app_label, "model": meta.model_name, "group": str(meta.app_config.verbose_name),
                "title": str(meta.verbose_name_plural).capitalize(), "count": cls._default_manager.count(),
            })
        return Response(sorted(rows, key=lambda r: (r["group"], r["title"])))


class ListView(ConsoleView):
    def get(self, request, app, model):
        cls, model_admin, req = self.admin_for(app, model)
        qs = model_admin.get_queryset(req)
        query = request.query_params.get("q", "").strip()
        if query:
            qs, duplicates = model_admin.get_search_results(req, qs, query)
            if duplicates:
                qs = qs.distinct()
        if not qs.ordered:
            qs = qs.order_by("-pk")
        page = Paginator(qs, 25).get_page(request.query_params.get("page"))
        names = model_admin.get_list_display(req)
        return Response({
            "title": str(cls._meta.verbose_name_plural).capitalize(),
            "singular": str(cls._meta.verbose_name),
            "columns": [str(label_for_field(n, cls, model_admin)) for n in names],
            "rows": [{"pk": str(o.pk), "cells": [column(n, o, model_admin) for n in names]} for o in page],
            "page": page.number, "pages": page.paginator.num_pages, "total": page.paginator.count,
            "searchable": bool(model_admin.get_search_fields(req)),
            "can_add": model_admin.has_add_permission(req),
            "can_delete": model_admin.has_delete_permission(req),
            "actions": [
                {"name": name, "label": str(label) % {"verbose_name_plural": cls._meta.verbose_name_plural}}
                for name, (_, _, label) in model_admin.get_actions(req).items() if name != "delete_selected"
            ],
        })


class ActionView(ConsoleView):
    def post(self, request, app, model):
        cls, model_admin, req = self.admin_for(app, model)
        action = model_admin.get_actions(req).get(request.data.get("action"))
        if not action or request.data.get("action") == "delete_selected":
            raise NotFound("Unknown action.")
        ids = request.data.get("ids") or []
        with transaction.atomic():
            action[0](model_admin, req, model_admin.get_queryset(req).filter(pk__in=ids))
            log_activity(request, f"action:{action[1]}"[:40], after={"model": cls._meta.label, "ids": ids})
        return Response({"detail": "Done."})


class RecordView(ConsoleView):
    """GET the form (pk omitted = blank), POST to create or update, DELETE to remove."""

    def build(self, cls, model_admin, req, obj, data=None, files=None):
        change = obj is not None
        allowed = model_admin.has_change_permission(req, obj) if change else model_admin.has_add_permission(req)
        form_class = model_admin.get_form(req, obj, change=change)
        form = form_class(data, files, instance=obj) if data is not None else form_class(instance=obj)
        if cls is User:
            # Administrators are only created or removed from the command line.
            if "is_superuser" in form.fields:
                form.fields["is_superuser"].disabled = True
            if obj and obj.is_superuser and "is_active" in form.fields:
                form.fields["is_active"].disabled = True
            if not change:
                form.fields["username"].required = False

        inlines = []
        if change or cls is not User:
            parent = obj if change else cls()
            seen = {}
            for formset_class, inline in model_admin.get_formsets_with_inlines(req, obj):
                prefix = formset_class.get_default_prefix()
                seen[prefix] = seen.get(prefix, 0) + 1
                if seen[prefix] > 1:
                    prefix = f"{prefix}-{seen[prefix]}"
                kwargs = {"instance": parent, "prefix": prefix, "queryset": inline.get_queryset(req)}
                if data is not None:
                    kwargs.update(data=data, files=files)
                inlines.append((formset_class(**kwargs), inline))
        return form, inlines, allowed

    def get(self, request, app, model, pk=None):
        cls, model_admin, req = self.admin_for(app, model)
        obj = self.object_for(model_admin, req, pk) if pk else None
        form, inlines, allowed = self.build(cls, model_admin, req, obj)
        if not obj and not allowed:
            raise PermissionDenied("Records of this type cannot be added.")

        readonly = set(model_admin.get_readonly_fields(req, obj))
        names = []
        for _, options in model_admin.get_fieldsets(req, obj):
            for item in options["fields"]:
                names.extend(item if isinstance(item, (list, tuple)) else [item])
        fields = []
        for name in names:
            if allowed and name in form.fields and name not in readonly:
                fields.append(describe(form, name))
            elif obj and name != "password":
                fields.append({"type": "readonly", "label": str(label_for_field(name, cls, model_admin)), "value": column(name, obj, model_admin)})

        groups = []
        for formset, inline in inlines:
            can_add = allowed and inline.has_add_permission(req, obj)
            groups.append({
                "title": str(inline.verbose_name_plural).capitalize(),
                "prefix": formset.prefix,
                "can_add": bool(can_add),
                "can_delete": bool(allowed and formset.can_delete and inline.has_delete_permission(req, obj)),
                "management": {f.html_name: f.value() for f in formset.management_form},
                "rows": [{"label": str(f.instance), "fields": [describe(f, n) for n in f.fields if n != "DELETE"]} for f in formset.initial_forms],
                "blank": [describe(formset.empty_form, n) for n in formset.empty_form.fields if n != "DELETE"] if can_add else [],
            })

        return Response({
            "title": str(obj) if obj else f"New {cls._meta.verbose_name}",
            "fields": fields, "inlines": groups,
            "can_save": allowed,
            "can_delete": bool(obj) and model_admin.has_delete_permission(req, obj) and not (cls is User and obj.is_superuser),
            "can_set_password": cls is User and bool(obj) and not obj.is_superuser,
            "prepopulated": {k: list(v) for k, v in model_admin.get_prepopulated_fields(req, obj).items()} if allowed and not obj else {},
        })

    def post(self, request, app, model, pk=None):
        cls, model_admin, req = self.admin_for(app, model)
        obj = self.object_for(model_admin, req, pk) if pk else None
        was_active = getattr(obj, "is_active", None)
        change = obj is not None
        try:
            with transaction.atomic():
                form, inlines, allowed = self.build(cls, model_admin, req, obj, request.POST, request.FILES)
                if not allowed:
                    raise PermissionDenied("This record is read-only.")
                valid = form.is_valid()
                # Inline forms validate against the parent instance built by the main form.
                formsets = [fs for fs, _ in inlines]
                for formset in formsets:
                    formset.instance = form.instance
                if not all([valid] + [fs.is_valid() for fs in formsets]):
                    errors = {form.add_prefix(k) if k != "__all__" else k: list(v) for k, v in form.errors.items()}
                    for fs in formsets:
                        errors.update({f"{fs.prefix}": list(fs.non_form_errors())} if fs.non_form_errors() else {})
                        for f in fs.forms:
                            errors.update({f.add_prefix(k): list(v) for k, v in f.errors.items()})
                    return Response({"error": {"message": "Please correct the errors below.", "fields": errors}}, status=400)
                saved = form.save(commit=False)
                model_admin.save_model(req, saved, form, change)
                model_admin.save_related(req, form, formsets, change)
                if cls is User:
                    if not change:
                        CustomerProfile.objects.get_or_create(user=saved)
                    elif was_active and not saved.is_active:
                        revoke_all_tokens(saved)
                changed = [f for f in form.changed_data if "password" not in f]
                log_activity(request, "update" if change else "create", saved, after={"changed": changed})
        except IntegrityError:
            return Response({"error": {"message": "That conflicts with an existing record (a value that must be unique is already used)."}}, status=400)
        return Response({"pk": str(saved.pk), "detail": "Saved."}, status=200 if change else 201)

    def delete(self, request, app, model, pk=None):
        cls, model_admin, req = self.admin_for(app, model)
        if pk is None:
            raise NotFound()
        obj = self.object_for(model_admin, req, pk)
        if not model_admin.has_delete_permission(req, obj) or (cls is User and obj.is_superuser):
            raise PermissionDenied("This record cannot be removed here.")
        _, counts, missing, protected = get_deleted_objects([obj], req, admin.site)
        if missing or protected:
            reason = f"Still used by: {', '.join(map(str, protected))}" if protected else f"It is linked to protected records: {', '.join(map(str, missing))}"
            return Response({"error": {"message": f"Cannot remove. {reason}"[:600]}}, status=409)
        if request.query_params.get("preview"):
            return Response({"will_delete": {str(k): v for k, v in counts.items()}})
        with transaction.atomic():
            log_activity(request, "delete", obj, before={"label": str(obj)})
            model_admin.delete_model(req, obj)
        return Response(status=204)


class PasswordView(ConsoleView):
    def post(self, request, app, model, pk):
        cls, model_admin, req = self.admin_for(app, model)
        if cls is not User:
            raise NotFound()
        user = self.object_for(model_admin, req, pk)
        if user.is_superuser:
            raise PermissionDenied("Change administrator passwords with: manage.py changepassword")
        form = SetPasswordForm(user, request.data)
        if not form.is_valid():
            return Response({"error": {"message": "Password not accepted.", "fields": form.errors}}, status=400)
        form.save()
        revoke_all_tokens(user)
        log_activity(request, "set_password", user)
        return Response({"detail": "Password updated."})


for view in (IndexView, ListView, ActionView, RecordView, PasswordView):
    extend_schema(exclude=True)(view)

urlpatterns = [
    path("manage/", IndexView.as_view()),
    path("manage/<str:app>/<str:model>/", ListView.as_view()),
    path("manage/<str:app>/<str:model>/action/", ActionView.as_view()),
    path("manage/<str:app>/<str:model>/new/", RecordView.as_view()),
    path("manage/<str:app>/<str:model>/<str:pk>/", RecordView.as_view()),
    path("manage/<str:app>/<str:model>/<str:pk>/password/", PasswordView.as_view()),
]
