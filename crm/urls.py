from django.urls import path

from . import views

urlpatterns = [
    path("", views.ana_sayfa, name="ana_sayfa"),
    path("gelen-kutusu/", views.gelen_kutusu, name="gelen_kutusu"),
    path("gelen-kutusu/liste/", views.gelen_kutusu_listesi, name="gelen_kutusu_listesi"),
    path("basvuru/<int:pk>/kart/", views.aday_karti, name="aday_karti"),
    path("basvuru/<int:pk>/telefon/", views.telefon_goster, name="telefon_goster"),
    path("basvuru/<int:pk>/<slug:eylem>/", views.kart_eylemi, name="kart_eylemi"),
    path("arama/", views.arama_cubugu, name="arama_cubugu"),
    path("arama/<int:pk>/sonuc/", views.arama_sonucu, name="arama_sonucu"),
    path("randevular/", views.randevular, name="randevular"),
    path("randevu/<int:pk>/sonuc/", views.randevu_sonucu, name="randevu_sonucu"),
    path("randevu/doktorlar/", views.subenin_doktorlari, name="subenin_doktorlari"),
    path("durum/", views.durum_degistir, name="durum_degistir"),
    path("demo/temas-uret/", views.temas_uret_gorunumu, name="temas_uret"),
    path("pano/", views.pano, name="pano"),
    path("pano/ata/<int:pk>/", views.pano_ata, name="pano_ata"),
    path("pano/devret/<int:pk>/", views.pano_devret, name="pano_devret"),
]
