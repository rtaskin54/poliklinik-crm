from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("giris/", auth_views.LoginView.as_view(), name="giris"),
    path("cikis/", auth_views.LogoutView.as_view(), name="cikis"),
    path("yonetim/", admin.site.urls),
    path("", include("geri_bildirim.urls")),
    path("", include("crm.urls")),
]
