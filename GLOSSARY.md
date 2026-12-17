# Poliklinik Çağrı Merkezi CRM

Doktor polikliniğinin (3 şube) çağrı merkezine reklam mecralarından gelen başvuruların toplandığı, işlendiği ve analiz edildiği sistem.

## Dil

**Kişi**:
Telefon numarasıyla tekil olarak tanınan, polikliniğe herhangi bir kanaldan ulaşmış insan; tüm **Temas**lar bir **Kişi**ye bağlanır.
_Avoid_: Kontak, müşteri, data

**Başvuru**:
Bir **Kişi**nin polikliniğe tek bir yolculuğu: kendi reklam kaynağı, aşaması, sorumlu **Temsilci**si ve tercih edilen **Şube**si vardır. Bir **Başvuru**nun hastası, **Kişi**nin kendisi ya da bir yakını olabilir (ör. çocuğu için arayan anne); aile bireyleri için aynı **Kişi**ye ayrı **Başvuru**lar açılabilir.
_Avoid_: Lead, fırsat, talep

**Aday**:
Açık bir **Başvuru**su olan ve henüz **Hasta** olmamış **Kişi**.
_Avoid_: Lead, data, müşteri adayı, kayıt

**Hasta**:
Polikliniğe gelip hizmet almış insan; bir **Başvuru**nun hastası randevuya geldiğinde **Hasta** olur. **Hasta**, **Başvuru**yu yapan **Kişi**den farklı olabilir.
_Avoid_: Müşteri, danışan

**Temas**:
Bir kişiyle tek bir etkileşim: bir mesaj konuşması, bir arama ya da bir form gönderimi. Her **Temas** bir **Kişi**ye ve varsa onun açık **Başvuru**suna bağlanır; farklı kanallardan gelen **Temas**lar aynı **Kişi**de birleşir.
_Avoid_: Data, kayıt, iletişim

**Şube**:
Polikliniğin hizmet verdiği fiziksel lokasyonlardan biri; bir **Aday**ın randevusu bir **Şube**ye verilir. Şube sayısı zamanla artar.
_Avoid_: Klinik, lokasyon, merkez

**Randevu**:
Bir **Başvuru**nun hastasına bir **Şube**de bir doktordan verilen tarih-saat; sonucu geldi, gelmedi ya da iptal olarak işaretlenir. Bir **Başvuru**nun aynı anda tek bekleyen **Randevu**su olur; "geldi" **Başvuru**yu kapatır ve hastayı **Hasta** yapar.
_Avoid_: Rezervasyon, seans, muayene

**Çağrı Merkezi**:
Tüm **Şube**ler adına **Aday**larla **Temas** kuran, tek merkezde çalışan **Temsilci** ekibi.
_Avoid_: Call center, santral (santral telefon altyapısıdır, ekip değil)

**Mesai**:
**Çağrı Merkezi**'nin **Temas** karşıladığı saatler. Dönüş hedeflerinin süresi yalnızca mesai içinde işler; mesai dışında gelen bir **Temas**ın hedefi bir sonraki mesai başlangıcından itibaren sayılır.
_Avoid_: Çalışma saatleri, açık saatler

**Temsilci**:
**Çağrı Merkezi**'nde **Aday**larla **Temas** kuran ve **Başvuru**ları yürüten kişi; şube personeli (resepsiyon) **Temsilci** değildir.
_Avoid_: Çalışan, agent, operatör, müşteri temsilcisi

**Kalite Değerlendirmesi**:
Bir **Temsilci**nin tek bir arama **Temas**ının, bir Süpervizör ya da Yönetici tarafından konuşma kaydı dinlenerek sabit bir formla 0-100 arasında puanlanması. Kimse kendi **Temas**ını değerlendiremez.
_Avoid_: Puanlama kaydı, kalite kaydı, QA

**Değerlendirme kuyruğu**:
**Kalite Değerlendirmesi** bekleyen arama **Temas**larının listesi.
_Avoid_: Puanlanacak kayıtlar
