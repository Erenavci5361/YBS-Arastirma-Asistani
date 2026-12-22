# Web of Science ve Scopus'tan makale listesi verme — adım adım

Bu rehber, üniversite erişiminle Web of Science (WoS) ve Scopus'ta arama yapıp sonucu asistana nasıl
vereceğini anlatır. **İsteğe bağlıdır:** dosya koymazsan tarama yine OpenAlex ve Crossref ile yapılır.

## Kısa özet (5 adım)

1. Üniversite kütüphanesi sayfasından (kampüs ağı ya da kütüphane uzaktan erişimi) WoS veya Scopus'a gir.
2. Aşağıdaki tablodan o günün konusunun **arama cümlesini kopyala**, gelişmiş aramaya yapıştır.
3. Sonuçları **dışa aktar** (biçimler aşağıda). Yalnız künye yeterli; özet kutusunu işaretlemene gerek yok.
4. İnen dosyayı o konunun klasörüne koy: `iceaktarim/<konu klasörü>/wos/` ya da `.../scopus/`.
5. Konunun günü **gelmeden önce** koy (bilgisayarı açınca tarama dosyayı kendiliğinden alır). Geç kaldıysan
   Claude Code oturumunda "WoS dosyasını ekle" demen yeterli.

Dosyanın doğru yerde olup olmadığını denetlemek için (hiçbir şey yazmaz):

```powershell
.venv\Scripts\python -m ybs_asistan iceaktar-kontrol
```

## Dışa aktarma ayarları

| Veri tabanı | Menü | Biçim | Alanlar |
|---|---|---|---|
| **Web of Science** | Export → *RIS (other reference software)* veya *Plain text file* | `.ris` ya da `savedrecs.txt` | *Author, Title, Source* yeterli |
| **Scopus** | Export → *RIS* veya *CSV* | `.ris` ya da `scopus.csv` | *Citation information* yeterli |

BibTeX (`.bib`) da kabul edilir. Arama başına en çok birkaç yüz kayıt yeterli; 3000'i geçen dosya reddedilir.

## Güvenlik ve lisans (neden böyle)

- **Elle yap:** Aramayı ve dışa aktarmayı sen yaparsın; asistan hesabınla giriş yapmaz, otomatik indirmez
  (KTÜ e-kaynak sözleşmesi md. 5.1.5: robot yazılımla sistematik indirme yasak).
- **Dosyalar bilgisayarında kalır:** `iceaktarim/` Git'e girmez, GitHub'a gönderilmez (md. 5.1.6).
- **Dosyadan yalnız künye okunur:** başlık, yazar, yıl, dergi, cilt/sayı/sayfa, DOI. Özet ve anahtar kelimeler
  okunmaz; özetler DOI ile açık kaynaktan (OpenAlex) alınır.
- Kullanım kişisel ve akademiktir (md. 4.1). Emin olmadığın durumda kütüphaneye sor.

## Konu konu arama cümleleri ve klasörler

Arama cümleleri, konunun dayanak kuramını YZ bağlamıyla birlikte arar ve 2020–2026 yıllarıyla sınırlar.
Sonuç **30'dan azsa** cümlenin başındaki kuram kısmını silip yeniden dene.

### Gün 1 · 24 Aralık — Üretken YZ destekli self-servis analitikte görev-teknoloji uyumu

Dayanak kuram: Görev-Teknoloji Uyumu (TTF) ve Bilişsel Uyum Kuramı

- Klasör: `iceaktarim/uretken-yz-destekli-self-servis-analitik-831552/wos/` ve `iceaktarim/uretken-yz-destekli-self-servis-analitik-831552/scopus/`

Web of Science (Advanced Search):

```text
TS=(("task-technology fit" OR "cognitive fit") AND ("generative AI analytics" OR "conversational analytics" OR "natural language interface to data" OR "self-service business intelligence")) AND PY=(2020-2026) AND DT=(Article OR Review)
```

Scopus (Advanced document search):

```text
TITLE-ABS-KEY(("task-technology fit" OR "cognitive fit") AND ("generative AI analytics" OR "conversational analytics" OR "natural language interface to data" OR "self-service business intelligence")) AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (DOCTYPE(ar) OR DOCTYPE(re))
```

### Gün 2 · 26 Aralık — Yapay zekâ yeteneğinin firma performansına etkisi: kaynak temelli görüş

Dayanak kuram: Kaynak Temelli Görüş (KTG) ve Dinamik Yetenekler

- Klasör: `iceaktarim/yapay-zeka-yeteneginin-firma-performansi-50836a/wos/` ve `iceaktarim/yapay-zeka-yeteneginin-firma-performansi-50836a/scopus/`

Web of Science (Advanced Search):

```text
TS=(("resource-based view" OR "dynamic capabilities" OR "AI capability") AND ("firm performance" OR "artificial intelligence resources")) AND PY=(2020-2026) AND DT=(Article OR Review)
```

Scopus (Advanced document search):

```text
TITLE-ABS-KEY(("resource-based view" OR "dynamic capabilities" OR "AI capability") AND ("firm performance" OR "artificial intelligence resources")) AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (DOCTYPE(ar) OR DOCTYPE(re))
```

### Gün 3 · 28 Aralık — Makine öğrenmesi tabanlı sistemlerin başarısı: DeLone ve McLean modeli

Dayanak kuram: DeLone ve McLean Bilgi Sistemleri Başarı Modeli

- Klasör: `iceaktarim/makine-ogrenmesi-tabanli-sistemlerin-bas-6a33b4/wos/` ve `iceaktarim/makine-ogrenmesi-tabanli-sistemlerin-bas-6a33b4/scopus/`

Web of Science (Advanced Search):

```text
TS=(("IS success model" OR "DeLone and McLean") AND ("AI-based system success" OR "machine learning system" OR "information quality" OR "net benefits")) AND PY=(2020-2026) AND DT=(Article OR Review)
```

Scopus (Advanced document search):

```text
TITLE-ABS-KEY(("IS success model" OR "DeLone and McLean") AND ("AI-based system success" OR "machine learning system" OR "information quality" OR "net benefits")) AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (DOCTYPE(ar) OR DOCTYPE(re))
```

### Gün 4 · 30 Aralık — İş yerinde yapay zekâ kullanımı ve çalışanlarda teknostres

Dayanak kuram: Teknostres Kuramı (yaratıcılar ve engelleyiciler)

- Klasör: `iceaktarim/is-yerinde-yapay-zeka-kullanimi-ve-calis-1a4e02/wos/` ve `iceaktarim/is-yerinde-yapay-zeka-kullanimi-ve-calis-1a4e02/scopus/`

Web of Science (Advanced Search):

```text
TS=(("technostress" OR "techno-overload" OR "techno-insecurity") AND ("artificial intelligence" OR "AI-induced stress" OR "technostress creators" OR "technostress inhibitors")) AND PY=(2020-2026) AND DT=(Article OR Review)
```

Scopus (Advanced document search):

```text
TITLE-ABS-KEY(("technostress" OR "techno-overload" OR "techno-insecurity") AND ("artificial intelligence" OR "AI-induced stress" OR "technostress creators" OR "technostress inhibitors")) AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (DOCTYPE(ar) OR DOCTYPE(re))
```

### Gün 5 · 1 Ocak — Algoritmik yönetim ve çalışan motivasyonu: öz-belirleme kuramı

Dayanak kuram: Öz-Belirleme Kuramı

- Klasör: `iceaktarim/algoritmik-yonetim-ve-calisan-motivasyon-9c8718/wos/` ve `iceaktarim/algoritmik-yonetim-ve-calisan-motivasyon-9c8718/scopus/`

Web of Science (Advanced Search):

```text
TS=(("self-determination theory" OR "basic psychological needs") AND ("algorithmic management" OR "worker autonomy" OR "work motivation" OR "gig work")) AND PY=(2020-2026) AND DT=(Article OR Review)
```

Scopus (Advanced document search):

```text
TITLE-ABS-KEY(("self-determination theory" OR "basic psychological needs") AND ("algorithmic management" OR "worker autonomy" OR "work motivation" OR "gig work")) AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (DOCTYPE(ar) OR DOCTYPE(re))
```

### Gün 6 · 3 Ocak — Kamu kurumlarında yapay zekâ benimsemesi: kurumsal kuram

Dayanak kuram: Kurumsal Kuram (kurumsal eşbiçimlilik)

- Klasör: `iceaktarim/kamu-kurumlarinda-yapay-zeka-benimsemesi-f6dabe/wos/` ve `iceaktarim/kamu-kurumlarinda-yapay-zeka-benimsemesi-f6dabe/scopus/`

Web of Science (Advanced Search):

```text
TS=(("institutional theory" OR "institutional isomorphism" OR "institutional pressures") AND ("public sector AI adoption" OR "government artificial intelligence" OR "digital transformation")) AND PY=(2020-2026) AND DT=(Article OR Review)
```

Scopus (Advanced document search):

```text
TITLE-ABS-KEY(("institutional theory" OR "institutional isomorphism" OR "institutional pressures") AND ("public sector AI adoption" OR "government artificial intelligence" OR "digital transformation")) AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (DOCTYPE(ar) OR DOCTYPE(re))
```

### Gün 7 · 5 Ocak — Yapay zekâ ve çevresel sürdürülebilirlik: yeşil bilgi sistemleri

Dayanak kuram: Doğal Kaynak Temelli Görüş ve İnanç-Eylem-Sonuç (BAO) Çerçevesi

- Klasör: `iceaktarim/yapay-zeka-ve-cevresel-surdurulebilirlik-07cf00/wos/` ve `iceaktarim/yapay-zeka-ve-cevresel-surdurulebilirlik-07cf00/scopus/`

Web of Science (Advanced Search):

```text
TS=(("natural-resource-based view" OR "belief-action-outcome" OR "green information systems") AND ("artificial intelligence" OR "environmental sustainability" OR "green AI" OR "sustainable operations")) AND PY=(2020-2026) AND DT=(Article OR Review)
```

Scopus (Advanced document search):

```text
TITLE-ABS-KEY(("natural-resource-based view" OR "belief-action-outcome" OR "green information systems") AND ("artificial intelligence" OR "environmental sustainability" OR "green AI" OR "sustainable operations")) AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (DOCTYPE(ar) OR DOCTYPE(re))
```

### Gün 8 · 7 Ocak — Endüstri 5.0'da insan–yapay zekâ iş birliği: sosyoteknik sistemler

Dayanak kuram: Sosyoteknik Sistemler Yaklaşımı

- Klasör: `iceaktarim/endustri-5-0-da-insanyapay-zeka-is-birli-749d4b/wos/` ve `iceaktarim/endustri-5-0-da-insanyapay-zeka-is-birli-749d4b/scopus/`

Web of Science (Advanced Search):

```text
TS=(("sociotechnical systems" OR "socio-technical") AND ("Industry 5.0" OR "human-centric manufacturing" OR "human-AI collaboration" OR "joint optimization")) AND PY=(2020-2026) AND DT=(Article OR Review)
```

Scopus (Advanced document search):

```text
TITLE-ABS-KEY(("sociotechnical systems" OR "socio-technical") AND ("Industry 5.0" OR "human-centric manufacturing" OR "human-AI collaboration" OR "joint optimization")) AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (DOCTYPE(ar) OR DOCTYPE(re))
```

