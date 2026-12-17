from django.urls import path

from . import views

urlpatterns = [
    path("", views.ana_sayfa, name="ana_sayfa"),
    path("gelen-kutusu/", views.gelen_kutusu, name="gelen_kutusu"),
    path("gelen-kutusu/liste/", views.gelen_kutusu_listesi, name="gelen_kutusu_listesi"),
    path("durum/", views.durum_degistir, name="durum_degistir"),
    path("demo/temas-uret/", views.temas_uret_gorunumu, name="temas_uret"),
    path("pano/", views.pano, name="pano"),
]
