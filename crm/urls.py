from django.urls import path

from . import views

urlpatterns = [
    path("", views.ana_sayfa, name="ana_sayfa"),
    path("gelen-kutusu/", views.gelen_kutusu, name="gelen_kutusu"),
    path("pano/", views.pano, name="pano"),
]
