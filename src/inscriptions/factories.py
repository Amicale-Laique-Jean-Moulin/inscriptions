"""Model factories."""

import datetime
from decimal import Decimal

import factory

from inscriptions import models


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.User

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    first_name = "Camille"
    last_name = "Martin"
    password = factory.django.Password("password")


class DisciplineFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Discipline

    name = factory.Sequence(lambda n: f"Discipline {n}")
    slug = factory.Sequence(lambda n: f"discipline-{n}")


class SeasonFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Season

    start_date = factory.Sequence(lambda n: datetime.date(2000 + n, 9, 1))
    end_date = factory.LazyAttribute(
        lambda o: datetime.date(o.start_date.year + 1, 8, 31)
    )


class AddressFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Address

    street = "1 rue de la République"
    postal_code = "63000"
    city = "Clermont-Ferrand"


class PlaceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Place

    name = factory.Sequence(lambda n: f"Gymnase {n}")
    address = factory.SubFactory(AddressFactory)


class CourseFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Course

    discipline = factory.SubFactory(DisciplineFactory)
    season = factory.SubFactory(SeasonFactory)
    place = factory.SubFactory(PlaceFactory)
    weekday = models.Weekday.MONDAY
    start_time = datetime.time(18, 0)
    end_time = datetime.time(19, 30)
    price = Decimal("150.00")


class PersonFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Person

    managed_by = factory.SubFactory(UserFactory)
    first_name = "Lou"
    last_name = "Martin"
    birth_date = datetime.date(2015, 5, 12)
    address = factory.SubFactory(AddressFactory)


class OrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Order

    user = factory.SubFactory(UserFactory)
    season = factory.SubFactory(SeasonFactory)


class RegistrationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Registration

    order = factory.SubFactory(OrderFactory)
    person = factory.SubFactory(
        PersonFactory, managed_by=factory.SelfAttribute("..order.user")
    )
    course = factory.SubFactory(
        CourseFactory, season=factory.SelfAttribute("..order.season")
    )
    registered_by = factory.SelfAttribute("order.user")


class DiscountFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Discount

    name = factory.Sequence(lambda n: f"Réduction {n}")
    kind = models.DiscountKind.PERCENTAGE
    value = Decimal("10")


class OrderDiscountFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.OrderDiscount

    order = factory.SubFactory(OrderFactory)
    discount = factory.SubFactory(DiscountFactory)


class PaymentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Payment

    order = factory.SubFactory(OrderFactory)
    method = models.PaymentMethod.CHEQUE
    status = models.PaymentStatus.RECEIVED
    amount = Decimal("50.00")
