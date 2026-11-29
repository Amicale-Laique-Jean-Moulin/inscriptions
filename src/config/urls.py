"""URL configuration for the inscriptions project."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("inscriptions.urls")),
]
