from django.contrib import admin
from django.urls import path, include
from apps.api import views as api_views

urlpatterns = [
    path("", api_views.landing, name="landing"),
    path("admin/", admin.site.urls),
    path("dashboard/", include("apps.api.urls")),
]
