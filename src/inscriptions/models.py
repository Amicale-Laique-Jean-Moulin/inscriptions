"""Inscriptions domain models."""

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum

if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import RelatedManager


class BaseModel(models.Model):
    """Abstract base model with a UUID primary key and timestamps."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        abstract = True


class UserManager(BaseUserManager["User"]):
    """Manager for users identified by their email address."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("L'adresse e-mail est obligatoire.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self._create_user(email, password, **extra_fields)


class User(BaseModel, AbstractUser):
    """An account holder, logging in with their email address."""

    username = None  # ty: ignore[invalid-assignment]
    email = models.EmailField("adresse e-mail", unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()  # ty: ignore[invalid-assignment]

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"
        ordering = ["email"]

    def __str__(self) -> str:
        return self.email


class Discipline(BaseModel):
    """A thematic course (e.g. judo, dance, painting)."""

    name = models.CharField("nom", max_length=100, unique=True)
    slug = models.SlugField("slug", max_length=100, unique=True)

    class Meta:
        verbose_name = "discipline"
        verbose_name_plural = "disciplines"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Season(BaseModel):
    """A yearly season (e.g. 2026-2027), shared by all disciplines."""

    start_date = models.DateField("date de début", unique=True)
    end_date = models.DateField("date de fin", unique=True)

    class Meta:
        verbose_name = "saison"
        verbose_name_plural = "saisons"
        ordering = ["-start_date"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gt=models.F("start_date")),
                name="season_end_after_start",
                violation_error_message=(
                    "La date de fin doit être postérieure à la date de début."
                ),
            ),
        ]

    def __str__(self) -> str:
        if self.start_date.year == self.end_date.year:
            return str(self.start_date.year)
        return f"{self.start_date.year}-{self.end_date.year}"


class Address(BaseModel):
    """A postal address, shared by persons (a household) or used by places."""

    street = models.CharField("adresse", max_length=255)
    complement = models.CharField("complément d'adresse", max_length=255, blank=True)
    postal_code = models.CharField("code postal", max_length=5)
    city = models.CharField("ville", max_length=100)

    class Meta:
        verbose_name = "adresse"
        verbose_name_plural = "adresses"
        ordering = ["city", "street"]

    def __str__(self) -> str:
        return f"{self.street}, {self.postal_code} {self.city}"


class Place(BaseModel):
    """A place where courses take place."""

    name = models.CharField("nom", max_length=100, unique=True)
    address = models.ForeignKey(
        Address,
        verbose_name="adresse",
        on_delete=models.PROTECT,
        related_name="places",
    )

    class Meta:
        verbose_name = "lieu"
        verbose_name_plural = "lieux"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Weekday(models.IntegerChoices):
    """Days of the week (Monday is 0, as in Python's datetime)."""

    MONDAY = 0, "lundi"
    TUESDAY = 1, "mardi"
    WEDNESDAY = 2, "mercredi"
    THURSDAY = 3, "jeudi"
    FRIDAY = 4, "vendredi"
    SATURDAY = 5, "samedi"
    SUNDAY = 6, "dimanche"


class Course(BaseModel):
    """A weekly recurring course of a discipline, during a season, in a place."""

    discipline = models.ForeignKey(
        Discipline,
        verbose_name="discipline",
        on_delete=models.PROTECT,
        related_name="courses",
    )
    season = models.ForeignKey(
        Season,
        verbose_name="saison",
        on_delete=models.PROTECT,
        related_name="courses",
    )
    place = models.ForeignKey(
        Place,
        verbose_name="lieu",
        on_delete=models.PROTECT,
        related_name="courses",
    )
    # Free text describing the expected level (e.g. "Débutant", "Confirmé")
    name = models.CharField("nom", max_length=100, blank=True)
    weekday = models.PositiveSmallIntegerField("jour", choices=Weekday.choices)
    start_time = models.TimeField("heure de début")
    end_time = models.TimeField("heure de fin")
    capacity = models.PositiveSmallIntegerField(
        "nombre de places",
        null=True,
        blank=True,
        help_text="Laisser vide pour un nombre de places illimité.",
    )
    price = models.DecimalField("tarif", max_digits=8, decimal_places=2)

    if TYPE_CHECKING:
        registrations: RelatedManager[Registration]

    class Meta:
        verbose_name = "cours"
        verbose_name_plural = "cours"
        ordering = ["season", "discipline", "weekday", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="course_end_after_start",
                violation_error_message=(
                    "L'heure de fin doit être postérieure à l'heure de début."
                ),
            ),
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="course_price_positive",
                violation_error_message="Le tarif ne peut pas être négatif.",
            ),
        ]

    def __str__(self) -> str:
        # e.g. "Judo Débutant, lundi 18:00-19:30 (Gymnase)"
        title = f"{self.discipline} {self.name}" if self.name else str(self.discipline)
        return (
            f"{title}, {self.get_weekday_display()} "
            f"{self.start_time:%H:%M}-{self.end_time:%H:%M} ({self.place})"
        )

    @property
    def remaining_places(self) -> int | None:
        """Number of places left, or None when the capacity is unlimited."""
        if self.capacity is None:
            return None
        taken = self.registrations.filter(
            status__in=RegistrationStatus.active()
        ).count()
        return max(self.capacity - taken, 0)


class Person(BaseModel):
    """Someone attending courses (a parent, a child…), managed by an account."""

    managed_by = models.ForeignKey(
        User,
        verbose_name="géré par",
        on_delete=models.PROTECT,
        related_name="persons",
    )
    first_name = models.CharField("prénom", max_length=150)
    last_name = models.CharField("nom", max_length=150)
    birth_date = models.DateField("date de naissance")
    address = models.ForeignKey(
        Address,
        verbose_name="adresse",
        on_delete=models.PROTECT,
        related_name="persons",
    )

    class Meta:
        verbose_name = "personne"
        verbose_name_plural = "personnes"
        ordering = ["last_name", "first_name"]

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Order(BaseModel):
    """A set of registrations submitted together by an account, paid as a whole.

    An account can place several orders in the same season (e.g. a child
    registered in September, another child or course later).
    """

    user = models.ForeignKey(
        User,
        verbose_name="compte",
        on_delete=models.PROTECT,
        related_name="orders",
    )
    season = models.ForeignKey(
        Season,
        verbose_name="saison",
        on_delete=models.PROTECT,
        related_name="orders",
    )

    if TYPE_CHECKING:
        registrations: RelatedManager[Registration]
        discounts: RelatedManager[OrderDiscount]
        payments: RelatedManager[Payment]

    class Meta:
        verbose_name = "commande"
        verbose_name_plural = "commandes"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Commande {self.user} ({self.season}) du {self.created_at:%d/%m/%Y}"

    @property
    def subtotal(self) -> Decimal:
        """Sum of the prices of non-cancelled registrations."""
        result = self.registrations.exclude(
            status=RegistrationStatus.CANCELLED
        ).aggregate(total=Sum("price"))
        return result["total"] or Decimal(0)

    @property
    def discount_amount(self) -> Decimal:
        """Sum of the applied discounts."""
        result = self.discounts.aggregate(total=Sum("amount"))
        return result["total"] or Decimal(0)

    @property
    def total(self) -> Decimal:
        """Amount due, discounts included."""
        return max(self.subtotal - self.discount_amount, Decimal(0))

    @property
    def paid_amount(self) -> Decimal:
        """Sum of received payments."""
        result = self.payments.filter(status=PaymentStatus.RECEIVED).aggregate(
            total=Sum("amount")
        )
        return result["total"] or Decimal(0)

    @property
    def balance(self) -> Decimal:
        """Amount still due (negative when overpaid)."""
        return self.total - self.paid_amount


class RegistrationStatus(models.TextChoices):
    PENDING = "pending", "en attente"
    CONFIRMED = "confirmed", "validée"
    WAITING_LIST = "waiting_list", "liste d'attente"
    CANCELLED = "cancelled", "annulée"

    @classmethod
    def active(cls) -> list[str]:
        """Statuses taking a place in a course."""
        return [cls.PENDING, cls.CONFIRMED]


class Registration(BaseModel):
    """A person enrolled in a course."""

    order = models.ForeignKey(
        Order,
        verbose_name="commande",
        on_delete=models.PROTECT,
        related_name="registrations",
    )
    person = models.ForeignKey(
        Person,
        verbose_name="personne",
        on_delete=models.PROTECT,
        related_name="registrations",
    )
    course = models.ForeignKey(
        Course,
        verbose_name="cours",
        on_delete=models.PROTECT,
        related_name="registrations",
    )
    status = models.CharField(
        "statut",
        max_length=20,
        choices=RegistrationStatus.choices,
        default=RegistrationStatus.PENDING,
    )
    registered_by = models.ForeignKey(
        User,
        verbose_name="inscrit par",
        on_delete=models.PROTECT,
        related_name="registrations",
    )
    price = models.DecimalField(
        "tarif",
        max_digits=8,
        decimal_places=2,
        blank=True,
        help_text="Tarif du cours au moment de l'inscription (rempli automatiquement).",
    )
    notes = models.TextField("remarques", blank=True)

    class Meta:
        verbose_name = "inscription"
        verbose_name_plural = "inscriptions"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["person", "course"],
                condition=~models.Q(status="cancelled"),
                name="unique_active_registration",
                violation_error_message="Cette personne est déjà inscrite à ce cours.",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.person}, {self.course}"

    def save(self, *args, **kwargs):
        # Snapshot the course price, so later price changes do not alter orders
        if self.price is None:
            self.price = self.course.price
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if (
            self.order_id
            and self.course_id
            and self.order.season_id != self.course.season_id
        ):
            raise ValidationError(
                {"course": "Le cours doit appartenir à la saison de la commande."}
            )


class DiscountKind(models.TextChoices):
    PERCENTAGE = "percentage", "pourcentage"
    FIXED = "fixed", "montant fixe"


class Discount(BaseModel):
    """A reusable discount (e.g. "Réduction famille", "Second cours")."""

    name = models.CharField("nom", max_length=100, unique=True)
    kind = models.CharField("type", max_length=20, choices=DiscountKind.choices)
    value = models.DecimalField("valeur", max_digits=8, decimal_places=2)

    class Meta:
        verbose_name = "réduction"
        verbose_name_plural = "réductions"
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(value__gt=0),
                name="discount_value_positive",
                violation_error_message="La valeur doit être positive.",
            ),
            models.CheckConstraint(
                condition=~models.Q(kind="percentage") | models.Q(value__lte=100),
                name="discount_percentage_max_100",
                violation_error_message="Un pourcentage ne peut pas dépasser 100.",
            ),
        ]

    def __str__(self) -> str:
        unit = "%" if self.kind == DiscountKind.PERCENTAGE else "€"
        return f"{self.name} ({self.value} {unit})"

    def compute_amount(self, subtotal: Decimal) -> Decimal:
        """Discount amount for the given subtotal."""
        if self.kind == DiscountKind.PERCENTAGE:
            amount = subtotal * self.value / 100
        else:
            amount = self.value
        return min(amount, subtotal).quantize(Decimal("0.01"))


class OrderDiscount(BaseModel):
    """A discount applied to an order, with its computed amount (snapshot)."""

    order = models.ForeignKey(
        Order,
        verbose_name="commande",
        on_delete=models.CASCADE,
        related_name="discounts",
    )
    discount = models.ForeignKey(
        Discount,
        verbose_name="réduction",
        on_delete=models.PROTECT,
        related_name="+",
    )
    amount = models.DecimalField(
        "montant",
        max_digits=8,
        decimal_places=2,
        blank=True,
        help_text="Calculé automatiquement si laissé vide.",
    )

    class Meta:
        verbose_name = "réduction appliquée"
        verbose_name_plural = "réductions appliquées"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.discount.name} (-{self.amount} €)"

    def save(self, *args, **kwargs):
        if self.amount is None:
            self.amount = self.discount.compute_amount(self.order.subtotal)
        super().save(*args, **kwargs)


class PaymentMethod(models.TextChoices):
    CHEQUE = "cheque", "chèque"
    CASH = "cash", "espèces"
    TRANSFER = "transfer", "virement"
    HOLIDAY_VOUCHER = "holiday_voucher", "chèques vacances"
    PASS_SPORT = "pass_sport", "Pass'Sport"
    OTHER_AID = "other_aid", "autre aide (CAF, commune…)"
    ONLINE = "online", "paiement en ligne"


class PaymentStatus(models.TextChoices):
    PENDING = "pending", "en attente"
    RECEIVED = "received", "encaissé"
    FAILED = "failed", "échoué"


class Payment(BaseModel):
    """A payment (instalment) towards an order."""

    order = models.ForeignKey(
        Order,
        verbose_name="commande",
        on_delete=models.PROTECT,
        related_name="payments",
    )
    method = models.CharField(
        "moyen de paiement", max_length=20, choices=PaymentMethod.choices
    )
    status = models.CharField(
        "statut",
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
    )
    amount = models.DecimalField("montant", max_digits=8, decimal_places=2)
    due_date = models.DateField(
        "date d'encaissement prévue",
        null=True,
        blank=True,
        help_text="Pour les chèques à encaisser plus tard.",
    )
    reference = models.CharField(
        "référence",
        max_length=100,
        blank=True,
        help_text="Numéro de chèque, identifiant de transaction…",
    )
    notes = models.TextField("remarques", blank=True)

    class Meta:
        verbose_name = "paiement"
        verbose_name_plural = "paiements"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="payment_amount_positive",
                violation_error_message="Le montant doit être positif.",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.amount} € ({self.get_method_display()})"
