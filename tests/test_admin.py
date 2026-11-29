"""Smoke tests for the admin pages."""

import pytest
from django.contrib import admin
from django.test import Client
from django.urls import reverse

from inscriptions import factories

pytestmark = pytest.mark.django_db

MODEL_ADMINS = [model._meta for model in admin.site._registry]


@pytest.fixture
def admin_client() -> Client:
    client = Client()
    client.force_login(factories.UserFactory(is_staff=True, is_superuser=True))
    return client


@pytest.mark.parametrize("opts", MODEL_ADMINS, ids=lambda o: o.model_name)
@pytest.mark.parametrize("view", ["changelist", "add"])
def test_admin_pages(admin_client, opts, view):
    url = reverse(f"admin:{opts.app_label}_{opts.model_name}_{view}")

    assert admin_client.get(url).status_code == 200


def test_admin_order_change(admin_client):
    registration = factories.RegistrationFactory()
    factories.PaymentFactory(order=registration.order)
    url = reverse("admin:inscriptions_order_change", args=[registration.order.pk])

    response = admin_client.get(url)

    assert response.status_code == 200
    assert "Reste à payer" in response.text
