# Demo toplantısı senaryosu

Müşteriye yapılacak 45 dakikalık demo toplantısının akışı, süreleri ve sunucuya hazırlık listesi. Karar: [Demo toplantısı senaryosu](https://github.com/rtaskin54/poliklinik-crm/issues/30).

Bu belge jeneriktir: müşteri adı, giriş bilgisi ve müşteriye sorulacak sorular burada **yer almaz**. Sorular depo dışındaki listede durur. Giriş bilgileri yalnızca sunucudaki `.env` dosyasında ve geliştiricidedir.

## Sunum düzeni

- Tek sunucu (geliştirici), **çevrimiçi** toplantıda (Google Meet / Zoom) ekran paylaşımıyla; müşteri kendi yerinden izler.
- İki pencere açık:
  - **Normal pencere:** bir Temsilci hesabı, Gelen kutusu açık.
  - **Gizli pencere:** Yönetici hesabı, Pano (`/pano/`) açık.
- Toplantı boyunca çıkış ve yeniden giriş yapılmaz; rol değiştirmek için pencere değiştirilir.

## Süreler (toplam 45 dk)

| Bölüm | Süre | Pencere |
|---|---|---|
| 1. Açılış | ~30 sn | — |
| 2. Pano görüntüsü | 1–2 dk | Yönetici |
| 3. Temsilci akışı (canlı) | ~18 dk | Temsilci |
| 4. Panoya dönüş | ~8 dk | Yönetici |
| 5. Sonraki adımlar | ~3 dk | — |
| 6. Sorular | ~10 dk | — |
| 7. Deneme anlatımı | kalan süre (~3 dk) | Temsilci → Yönetici |

Süre sıkışırsa önce 4. bölümdeki pano tabloları kısaltılır.

## Akış

### 1. Açılış

> "Gördüğünüz her şey sahte veri; kanallar henüz bağlı değil."

### 2. Pano görüntüsü (Yönetici, 1–2 dk)

Pano **30 günlük** görünümde açılır (`/pano/?gun=30`; varsayılan 7 gün olduğu için adres bu hâliyle açılmalı). 7 günlük görünüm kullanılmaz: son günlerin Başvuruları henüz Randevuya ulaşmadığı için "Randevuya dönüşme" düşük ve kırmızı düşüş okuyla görünür (sunucu provasında %43, ▼20 puan); 30 günde %58. 30 günde fark oku çıkmaz (önceki dönemde veri yok), bu beklenen bir durum.

> "30 günlük bir ekip böyle görünür: kim müsait, bekleyen işler, dönüş süreleri, Başvurudan gelen hastaya kadar huni."

Ayrıntıya girilmez; 4. bölümde dönülecek.

### 3. Temsilci akışı (Temsilci, canlı)

Sağ alttaki **"Demo: Temas üret"** paneli ilk açıldığında:

> "Gerçekte bu Temas WhatsApp'tan, santralden ya da Meta formundan kendiliğinden gelir. Bağlantının takılacağı yer hazır; demoda bu panelle üretiyoruz."

**3a. Meta formu → yeni Aday → Randevu**

1. Simülatörde kanal **Meta formu**, telefon boş, Ad olarak akılda kalan bir ad yazılır (ör. "Ayşe Deneme"). **Temas üret**. Simülatörün altındaki sonuç satırında "yeni Başvuru açıldı · sorumlu: <sunucunun Temsilcisi>" yazmalı (yazmıyorsa hazırlıktaki "diğer Temsilciler çevrimdışı" adımı atlanmıştır).
2. Gelen kutusunda yeni iş, 5 dk dönüş sayacıyla en üstte görünür. Açılır: Aday kartı (Kişi + Başvuru, kaynak kampanya, telefon maskeli, "Göster" ile açılır).
3. Yazışma: bir giden mesaj yazılıp Enter. ("Demoda mesaj WhatsApp'a gitmez, yalnızca kaydedilir.") Sayaç kalkar: dönüş yapıldı.
4. Arama: **Ara** → üstte "Aranıyor" çubuğu → **Görüşüldü**.
5. Sağ panelde **Ulaşıldı**: takip tarihi zorunlu (yarın bir saat seçilir) → Kaydet.
6. **Randevu ver**: Şube, doktor, **bugün** ileri bir saat (saatler 15 dk aralıklı; bugün seçilirse Randevular ekranında hemen görünür). Aşama "Randevu verildi" olur.

**3b. Aynı Kişiden WhatsApp**

"Geldi"den **önce** yapılır: Başvuru açıkken gelen mesaj aynı Başvuruya bağlanır.

1. Simülatörde kanal **WhatsApp**, telefon alanına tıklanır, açılan listeden 3a'daki Kişi seçilir (en yeni Kişiler en üstte). **Temas üret**.
2. Sonuç satırı: "mevcut Başvuruya eklendi". Yeni Aday açılmaz; mesaj aynı kartta görünür.
   > "Kişi telefon numarasıyla bir kez tanınır; hangi kanaldan yazarsa yazsın aynı kartta birleşir. Başvuru ise o Kişinin polikliniğe tek bir yolculuğu."

**3a'nın sonu: geldi**

1. **Randevular** ekranı (bugün): 3a'daki Kişinin satırına kaydırılır, **Geldi**. (Sayfa yenilenip başa döner; üstteki mesaj "Randevu geldi" der.)
   > "Gerçekte bunu Resepsiyon işaretler; demoda bu ekran onun yerine."
   Başvuru kapanır, Kişi Hasta olur.

**3c. Kaçan arama**

1. Simülatörde kanal **Gelen arama**, telefon boş. **Temas üret**.
2. Üstte "Gelen arama · çalıyor" çubuğu çıkar. **Kaçtı**'ya basılır.
3. Gelen kutusunda (Benim) iş 15 dk dönüş sayacıyla görünür.
   > "Kaçan her arama bir göreve dönüşür; mesai içinde 15 dakikada geri aranmalı."

**Sözle anlatılanlar (canlı yapılmaz):**

- Randevuya **gelmedi** → Başvuru Ulaşıldı'ya döner, yeniden Randevu görevi açılır.
- Üç kez **Cevap yok** → Başvuru kendiliğinden Ulaşılamadı olur.

### 4. Panoya dönüş (Yönetici)

1. **ŞİMDİ bandı:** kim müsait / çevrimdışı, ortak kuyruk; "N iş dönüş hedefini aştı"ya tıklanınca o işler açılır ve tek tek **Ata** ile verilir. (Kaçan arama 15 dk dolunca buraya düşer.)
2. **Devir:** bandın altındaki "<Temsilci> çevrimdışı ve N açık işi var · **İşlerini devret**" uyarısından: bugünün işleri önceden seçili gelir; **sırayla** / tek Temsilciye / ortak kuyruğa → **Devret**.
   > "Biri hastalandığında ya da mesaiden çıktığında işleri tek tıkla dağıtılır."
3. **Göstergeler:** 5 dk ve 15 dk dönüş, kaçan arama oranı ve diğerleri; önceki döneme göre fark.
4. **Huni:** kısa bir süre **Bugün** görünümüne geçilir: 3a'daki Aday hunide "Geldi"de görünür. Sonra 30 gün görünümüne dönülür. Bugün görünümünde göstergelere değinilmez: günün başında örnek küçük, değerler kötü görünür.
5. **Tablolar:** Kampanyalar ve Temsilciler. (Süre sıkışırsa ilk kısalan yer.)

### 5. Sonraki adımlar (~3 dk)

Tek liste hâlinde, demoda olmayan ve sonraki aşamada yapılacaklar:

- Gerçek kanal bağlantıları: WhatsApp, santral, Meta ve web formları
- İki adımlı giriş (2FA) ve erişim güvenliği
- Resepsiyon ve Süpervizör rolleri
- Konuşma kaydı dinlenerek puanlama formu (Kalite Değerlendirmesi)
- Pivot rapor

### 6. Sorular (~10 dk)

> **[Burada sorular: depo dışındaki listeden.]**

Toplantıda yalnızca gerçek entegrasyonu ve kurulumu belirleyen sorular sorulur; gerisi deneme süresine bırakılır.

### 7. Deneme anlatımı

1. Müşteriye 1–2 hafta kendi deneyeceği söylenir; adres ve giriş bilgileri toplantıdan sonra ayrıca gönderilecek.
2. Temsilci penceresinde sol alttaki **Geri bildirim** düğmesiyle canlı olarak tek bir geri bildirim yazılır.
3. Yönetici penceresinde **Geri bildirimler** (`/geri-bildirimler/`) açılır: yazılan geri bildirim, ekranı ve yazan hesapla görünür.
   > "Denerken aklınıza gelen her şeyi buradan yazın; hepsi bize böyle ulaşır."

## Hazırlık kontrol listesi

Sunucu komutları `/srv/crm` içinde çalıştırılır:

```sh
cd /srv/crm && docker compose exec web python manage.py demo_verisi --noinput
```

### Toplantıdan bir gün önce

- [ ] Sunucuda `demo_verisi` çalıştırıldı.
- [ ] Tam prova yapıldı: yukarıdaki akış baştan sona, iki pencereyle, süre tutularak.
- [ ] Pano **30 günlük** görünümde kontrol edildi: göstergeler inandırıcı, kırmızı düşüş yok.
- [ ] Provada çıkan pürüzler düzeltildi ya da bilet olarak açıldı.
- [ ] Müşteriye gönderilecek giriş bilgileri (adres, 1 Yönetici + 3 Temsilci kullanıcı adı, ortak şifre) ve "nasıl denenir" sayfası hazır; özel kanaldan gönderilecek.
- [ ] Depo dışındaki soru listesi elde.
- [ ] Çevrimiçi toplantı bağlantısı (Google Meet / Zoom) oluşturuldu ve müşteriye gönderildi.
- [ ] Ekran paylaşımı denendi: paylaşılan şey tek bir pencere değil **tüm ekran** (iki pencere arasında geçiş görünsün), yazılar karşı tarafta okunuyor (gerekirse tarayıcı yakınlaştırması), bildirimler kapalı.

### Toplantı sabahı

- [ ] Sunucuda `demo_verisi` **yeniden** çalıştırıldı (provanın Temasları silinir, ŞİMDİ bandı taze görünür). Komut geri bildirimlere dokunmaz; demo hesaplarını yeniden kurar ve **üç Temsilciyi de Müsait** yapar.
- [ ] Yönetici hesabıyla **Yönetim → Kullanıcılar** (`/yonetim/hesaplar/kullanici/`): sunucunun kullanmayacağı iki Temsilcinin Durumu **Çevrimdışı** yapıldı. Yoksa simülatörün ürettiği yeni işler sırayla dağıtılır ve 3a'daki Aday başka Temsilciye düşer; sunucu onunla çalışamaz. (Yan etkisi iyi: panoda "çevrimdışı ve N açık işi var" uyarısı çıkar, devir oradan gösterilir.)
- [ ] İki pencere açıldı ve girildi: normal pencerede Temsilci, gizli pencerede Yönetici; Yönetici penceresinde pano `/pano/?gun=30` ile açık.
- [ ] Pano açılıyor; simülatör paneli ve geri bildirim düğmesi görünüyor.
- [ ] Toplantıya birkaç dakika erken girildi; ses, görüntü ve ekran paylaşımı çalışıyor. Diğer sekme ve uygulamalar kapalı (paylaşılan ekranda giriş bilgisi ya da `.env` görünmesin).

### Deneme süresince (1–2 hafta)

- [ ] Toplantıdan sonra, giriş bilgileri gönderilmeden önce, çevrimdışı yapılan iki Temsilci yeniden **Müsait** yapıldı (deneme ekibi kendi durumunu üst çubuktan değiştirir).
- [ ] `demo_verisi` **çalıştırılmaz**: geri bildirimler dışındaki her şeyi, müşterinin denemelerini de siler.
- Pano göstergelerinin zamanla eskimesi kabul edilir. Müşteri sıfırlama isterse, ondan haber alınarak elle çalıştırılır.
- Geri bildirimler `/geri-bildirimler/` sayfasından izlenir, CSV olarak indirilebilir.
