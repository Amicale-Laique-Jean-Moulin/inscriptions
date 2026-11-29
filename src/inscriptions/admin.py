"""Inscriptions admin."""

from django.contrib import admin
from django.contrib.auth import admin as auth_admin

from inscriptions import models


class PersonInline(admin.TabularInline):
    model = models.Person
    extra = 0
    autocomplete_fields = ["address"]


@admin.register(models.User)
class UserAdmin(auth_admin.UserAdmin):
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Informations personnelles", {"fields": ("first_name", "last_name")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        ("Dates importantes", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "usable_password", "password1", "password2"),
            },
        ),
    )
    list_display = ["email", "first_name", "last_name", "is_staff"]
    search_fields = ["email", "first_name", "last_name"]
    ordering = ["email"]
    inlines = [PersonInline]


@admin.register(models.Discipline)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(models.Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ["__str__", "start_date", "end_date"]
    search_fields = ["start_date", "end_date"]


@admin.register(models.Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ["street", "postal_code", "city"]
    search_fields = ["street", "postal_code", "city"]


@admin.register(models.Place)
class PlaceAdmin(admin.ModelAdmin):
    list_display = ["name", "address"]
    search_fields = ["name", "address__city"]
    autocomplete_fields = ["address"]


@admin.register(models.Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = [
        "discipline",
        "name",
        "season",
        "weekday",
        "start_time",
        "end_time",
        "place",
        "capacity",
        "price",
    ]
    list_filter = ["season", "discipline", "place", "weekday"]
    search_fields = ["discipline__name", "name"]
    autocomplete_fields = ["discipline", "place"]


@admin.register(models.Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ["last_name", "first_name", "birth_date", "managed_by"]
    search_fields = ["last_name", "first_name", "managed_by__email"]
    autocomplete_fields = ["managed_by", "address"]


@admin.register(models.Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ["person", "course", "status", "price", "order", "created_at"]
    list_filter = ["status", "course__season", "course__discipline"]
    search_fields = ["person__last_name", "person__first_name"]
    autocomplete_fields = ["order", "person", "course", "registered_by"]


class RegistrationInline(admin.TabularInline):
    model = models.Registration
    extra = 0
    autocomplete_fields = ["person", "course", "registered_by"]


class OrderDiscountInline(admin.TabularInline):
    model = models.OrderDiscount
    extra = 0
    autocomplete_fields = ["discount"]


class PaymentInline(admin.TabularInline):
    model = models.Payment
    extra = 0


@admin.register(models.Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["__str__", "user", "season", "created_at"]
    list_filter = ["season"]
    search_fields = ["user__email", "registrations__person__last_name"]
    autocomplete_fields = ["user"]
    readonly_fields = ["subtotal", "discount_amount", "total", "paid_amount", "balance"]
    fields = ["user", "season", *readonly_fields]
    inlines = [RegistrationInline, OrderDiscountInline, PaymentInline]

    @admin.display(description="sous-total")
    def subtotal(self, obj: models.Order):
        return obj.subtotal if obj.pk and not obj._state.adding else "-"

    @admin.display(description="réductions")
    def discount_amount(self, obj: models.Order):
        return obj.discount_amount if obj.pk and not obj._state.adding else "-"

    @admin.display(description="total")
    def total(self, obj: models.Order):
        return obj.total if obj.pk and not obj._state.adding else "-"

    @admin.display(description="montant payé")
    def paid_amount(self, obj: models.Order):
        return obj.paid_amount if obj.pk and not obj._state.adding else "-"

    @admin.display(description="reste à payer")
    def balance(self, obj: models.Order):
        return obj.balance if obj.pk and not obj._state.adding else "-"


@admin.register(models.Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "value"]
    search_fields = ["name"]


@admin.register(models.Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["order", "amount", "method", "status", "due_date", "reference"]
    list_filter = ["method", "status", "order__season"]
    search_fields = ["reference", "order__user__email"]
    autocomplete_fields = ["order"]
