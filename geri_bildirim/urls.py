from django.urls import path

from . import views

urlpatterns = [
    path("geri-bildirim/", views.gonder, name="geri_bildirim_gonder"),
    path("geri-bildirimler/", views.liste, name="geri_bildirimler"),
    path("geri-bildirimler/csv/", views.disa_aktar, name="geri_bildirimler_csv"),
]
