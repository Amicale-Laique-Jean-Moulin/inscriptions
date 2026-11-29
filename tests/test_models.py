"""Tests for the inscriptions models."""

import datetime
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from inscriptions import factories, models

pytestmark = pytest.mark.django_db


# BaseModel


def test_base_model_uuid7_primary_key():
    discipline = factories.DisciplineFactory()

    assert discipline.id.version == 7


def test_base_model_timestamps():
    discipline = factories.DisciplineFactory()
    created_at, updated_at = discipline.created_at, discipline.updated_at

    discipline.name = "Judo"
    discipline.save()

    assert discipline.created_at == created_at
    assert discipline.updated_at > updated_at


# User


def test_user_manager_create_user():
    user = models.User.objects.create_user("Camille@EXAMPLE.com", "secret")

    assert user.email == "Camille@example.com"
    assert user.check_password("secret")
    assert not user.is_staff
    assert not user.is_superuser
    assert str(user) == "Camille@example.com"


def test_user_manager_create_superuser():
    user = models.User.objects.create_superuser("admin@example.com", "secret")

    assert user.is_staff
    assert user.is_superuser


def test_user_manager_requires_email():
    with pytest.raises(ValueError, match="L'adresse e-mail est obligatoire."):
        models.User.objects.create_user("", "secret")


# String representations


def test_str():
    address = factories.AddressFactory(
        street="1 rue Blatin", postal_code="63000", city="Clermont-Ferrand"
    )
    place = factories.PlaceFactory(name="Gymnase", address=address)
    course = factories.CourseFactory(
        discipline__name="Judo",
        season__start_date=datetime.date(2026, 9, 1),
        season__end_date=datetime.date(2027, 6, 30),
        place=place,
        name="Débutant",
        weekday=models.Weekday.MONDAY,
        start_time=datetime.time(18, 0),
        end_time=datetime.time(19, 30),
    )
    person = factories.PersonFactory(first_name="Lou", last_name="Martin")

    assert str(address) == "1 rue Blatin, 63000 Clermont-Ferrand"
    assert str(place) == "Gymnase"
    assert str(course.discipline) == "Judo"
    assert str(course.season) == "2026-2027"
    assert str(course) == "Judo Débutant, lundi 18:00-19:30 (Gymnase)"
    assert str(person) == "Lou Martin"


def test_course_str_without_name():
    course = factories.CourseFactory(discipline__name="Danse", place__name="Salle")

    assert str(course) == "Danse, lundi 18:00-19:30 (Salle)"


def test_season_str_same_year():
    season = factories.SeasonFactory(
        start_date=datetime.date(2027, 1, 1), end_date=datetime.date(2027, 6, 30)
    )

    assert str(season) == "2027"


# Constraints


def test_season_end_after_start():
    with pytest.raises(IntegrityError):
        factories.SeasonFactory(
            start_date=datetime.date(2026, 9, 1), end_date=datetime.date(2026, 9, 1)
        )


def test_course_end_after_start():
    with pytest.raises(IntegrityError):
        factories.CourseFactory(
            start_time=datetime.time(18, 0), end_time=datetime.time(17, 0)
        )


def test_registration_unique_active():
    registration = factories.RegistrationFactory()

    with pytest.raises(IntegrityError):
        factories.RegistrationFactory(
            order=registration.order,
            person=registration.person,
            course=registration.course,
        )


def test_registration_unique_active_allows_cancelled():
    registration = factories.RegistrationFactory(
        status=models.RegistrationStatus.CANCELLED
    )

    factories.RegistrationFactory(
        order=registration.order,
        person=registration.person,
        course=registration.course,
    )


def test_payment_amount_positive():
    with pytest.raises(IntegrityError):
        factories.PaymentFactory(amount=Decimal("0"))


def test_discount_percentage_max_100():
    with pytest.raises(IntegrityError):
        factories.DiscountFactory(value=Decimal("101"))


# Course


def test_course_remaining_places_unlimited():
    course = factories.CourseFactory(capacity=None)

    assert course.remaining_places is None


def test_course_remaining_places():
    course = factories.CourseFactory(capacity=3)
    order = factories.OrderFactory(season=course.season)
    for status in models.RegistrationStatus:
        factories.RegistrationFactory(order=order, course=course, status=status)

    # Only pending and confirmed registrations take a place
    assert course.remaining_places == 1


# Registration


def test_registration_price_snapshot():
    registration = factories.RegistrationFactory(course__price=Decimal("120.00"))
    registration.course.price = Decimal("200.00")
    registration.course.save()
    registration.refresh_from_db()

    assert registration.price == Decimal("120.00")


def test_registration_course_must_match_order_season():
    registration = factories.RegistrationFactory.build(
        order=factories.OrderFactory(), course=factories.CourseFactory()
    )

    with pytest.raises(ValidationError, match="saison de la commande"):
        registration.clean()


# Order


def test_order_amounts():
    order = factories.OrderFactory()
    factories.RegistrationFactory(order=order, course__price=Decimal("100.00"))
    factories.RegistrationFactory(order=order, course__price=Decimal("50.00"))
    factories.RegistrationFactory(
        order=order,
        course__price=Decimal("80.00"),
        status=models.RegistrationStatus.CANCELLED,
    )
    factories.OrderDiscountFactory(
        order=order,
        discount__kind=models.DiscountKind.PERCENTAGE,
        discount__value=Decimal("10"),
    )
    factories.PaymentFactory(order=order, amount=Decimal("60.00"))
    factories.PaymentFactory(
        order=order, amount=Decimal("30.00"), status=models.PaymentStatus.PENDING
    )
    factories.PaymentFactory(
        order=order, amount=Decimal("20.00"), status=models.PaymentStatus.FAILED
    )

    assert order.subtotal == Decimal("150.00")
    assert order.discount_amount == Decimal("15.00")
    assert order.total == Decimal("135.00")
    assert order.paid_amount == Decimal("60.00")
    assert order.balance == Decimal("75.00")


def test_order_empty_amounts():
    order = factories.OrderFactory()

    assert order.total == Decimal("0")
    assert order.balance == Decimal("0")


@pytest.mark.parametrize(
    ("kind", "value", "expected"),
    [
        (models.DiscountKind.PERCENTAGE, "15", "22.50"),
        (models.DiscountKind.FIXED, "20", "20.00"),
        (models.DiscountKind.FIXED, "500", "150.00"),
    ],
)
def test_discount_compute_amount(kind, value, expected):
    discount = factories.DiscountFactory.build(kind=kind, value=Decimal(value))

    assert discount.compute_amount(Decimal("150.00")) == Decimal(expected)
