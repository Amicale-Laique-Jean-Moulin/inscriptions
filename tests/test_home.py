from django.test import Client
from django.urls import reverse


def test_home_page(client: Client):
    """The home page is rendered in French."""
    response = client.get(reverse("inscriptions:home"))

    assert response.status_code == 200
    assert '<html lang="fr">' in response.text
    assert "Gestion des inscriptions" in response.text
