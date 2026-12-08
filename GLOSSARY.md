# Poliklinik Çağrı Merkezi CRM

Doktor polikliniğinin (3 şube) çağrı merkezine reklam mecralarından gelen başvuruların toplandığı, işlendiği ve analiz edildiği sistem.

## Dil

**Aday**:
Polikliniğe herhangi bir kanaldan başvurmuş ama henüz **Hasta** olmamış kişi.
_Avoid_: Lead, data, müşteri adayı, kayıt

**Hasta**:
Randevu alıp polikliniğe gelmiş kişi; bir **Aday** randevuya geldiğinde **Hasta** olur.
_Avoid_: Müşteri, danışan

**Temas**:
Bir kişiyle tek bir etkileşim: bir mesaj konuşması, bir arama ya da bir form gönderimi. Bir **Aday**ın birden çok **Temas**ı olabilir; farklı kanallardan gelen **Temas**lar aynı kişide birleşir.
_Avoid_: Data, kayıt, iletişim

**Şube**:
Polikliniğin hizmet verdiği fiziksel lokasyonlardan biri; bir **Aday**ın randevusu bir **Şube**ye verilir. Şube sayısı zamanla artar.
_Avoid_: Klinik, lokasyon, merkez

**Çağrı Merkezi**:
Tüm **Şube**ler adına **Aday**larla **Temas** kuran, tek merkezde çalışan ekip.
_Avoid_: Call center, santral (santral telefon altyapısıdır, ekip değil)
