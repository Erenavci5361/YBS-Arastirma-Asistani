## Eleme özeti (koşu #9, v1)

**Araştırma sorusu:** Beklenti-onay modelini kullanan ampirik çalışmalara göre kurumsal bilgi sistemlerinde (ör. ERP)
kullanım sürekliliği niyetini hangi değişkenler (onay, algılanan fayda, memnuniyet) ve hangi bağlam koşulları
açıklamaktadır?
(Seçim kaydı `plans/konu_secimleri/2026-12-16.json`; `kosu.toml` içinde SHA-256 ile bağlı.)

Kararlar yalnız künye ve özete dayanır ("(özete göre)"). Tam metinler bu aşamada okunmadı. Hakem durumu dergi
düzeyindedir. **Liste onaylanmadı. `approve` kullanıcıya aittir.**

Grup adları önceki koşularla uyumlu: `dogrudan_ssbi` = kurumsal/iş yeri bilgi sisteminde ECM ile ampirik çalışma,
`genel_bi` = iş yeri dışı veya bağlamı belirsiz ECM çalışması, replikasyon, deney; `kuramsal` = kavramsal model önerisi.
Zorunlu/gönüllü kullanım etiketi her kaydın `not` alanında (`kullanim: …`).

### Sayılar
- Havuz: 70 aday · Dahil önerisi: 4 · İnsana Sor: 14 (öncelik 1: 1, öncelik 2: 10, öncelik 3: 3) · Hariç: 52
- Hariç'in büyük çoğunluğu bağlam nedeniyle: tüketici uygulamaları (cüzdan, ulaşım, oyun, sosyal medya) ve öğrenci
  e-öğrenmesi (`kosu.toml` hariç ölçütleri).
- Kural dışı (eleyici) karar: yok.

### Önerilen set (Dahil, 4)
| No | Künye | Rol | Kullanım | Erişim | Neden |
|---|---|---|---|---|---|
| A23 | Hou (2016), *Information Development* | çekirdek | belirtilmemiş | yalnız özet | İş zekâsı sistemi, Tayvan elektronik, n=330; ECM vs TAM vs birleşik model |
| A25 | Halilović ve Čičić (2015), *Int. J. Business Information Systems* | çekirdek | belirtilmemiş | yalnız özet | Muhasebe-bütçe yazılımı, 2009 ve 2013 iki ölçüm; EECM-IS yollarının zamanla değişimi |
| A69 | Bøe vd. (2020), *Studies in Higher Education* | çekirdek | iş yeri | yalnız özet | Eğitimcilerin e-öğrenme sürekliliği; yönetsel teşvik ve amaç uyumu (bağlam koşulu) |
| A01 | Al Mamun vd. (2020), *Int. J. Human-Computer Interaction* | destekleyici | karma | yalnız özet | Bilişsel/duygusal memnuniyetle genişletilmiş ECM; iş yeri + kişisel kullanım |

### Öncelik-1 İnsana Sor
| No | Künye | Kural | Neden |
|---|---|---|---|
| A38 | Ekananda ve Fathurahman (2026), *Reviu Akuntansi, Manajemen, dan Bisnis* | K6 | **Tek açık zorunlu kullanım kanıtı:** G2E sistemi, 200 memur; güven en güçlü yordayıcı, onayın etkisi tamamen dolaylı. Hakem dayanağı bulunamadı. Tam metin erişilebilir. |

Öncelik 2'de dikkat çekenler: A42 (açık kaynak ERP için kavramsal ECM modeli; hakem belirsiz), A60 (Endonezya kamu
arşiv sistemi SRIKANDI; dayanak yalnız dergi beyanı), A48 (okul e-karne sistemi, 39 personel, betimsel), A46 ve A59
(çekirdek ECM yollarının replikasyonu/genişletmesi), A58 (üniversite dijital içerik). Öncelik 3 (özetsiz): **A66**
(*Computers in Industry*, Çin'de kurumsal sistem sürekliliği; başlığa göre doğrudan ilgili), A06 (*IJIM*, kabul öncesi
beklentiler), A63 (*GIQ*, çevrimiçi vergi beyanı).

### Kanıt sınırları
- **Kurumsal bağlam kanıtı çok az:** 70 kaydın yalnız 8'i iş yeri/kurumsal sistemle ilgili; **ERP için ampirik ECM
  çalışması havuzda yok** (A42 yalnız model önerisi, A66 özetsiz). Sorunun "ör. ERP" kısmı bu havuzla cevaplanamaz.
- **Zorunlu/gönüllü ayrımı:** Yalnız A38 açıkça zorunlu kullanım. Dahil kümesinde kullanımın zorunlu olup olmadığı
  özetlerde belirtilmemiş; bu bağlam koşulu sentezde karşılaştırılamaz.
- **Erişim:** Dahil 4 kaynağın tamamı yalnız özet; yöntem ayrıntısı ve sayfa numarası türetilemez.
- **Tarama sınırı:** O02 (üç anahtar ifadenin kesişimi) ve Türkçe sorgu O03 **0 sonuç** verdi. O01 84 sonuçtan 50'sini
  aldı; C01 Crossref ilgililik sıralaması tüketici çalışmalarını öne çıkardı. "ERP continuance", "enterprise system
  post-adoption", "mandatory use continuance" ve Bhattacherjee (2001) temel kaynağı için ayrı sorgu yok; temel kaynak
  havuzda değil. Daha iyi kapsam için hedefli ek tarama önerilir.
- **Mükerrer:** A18 ve A32 aynı özet, iki DOI sürümü (ikisi de tüketici bağlamı, Hariç).
- **Şüpheli içerik:** işaret yok; API 'notice' alanı veri olarak kaydedildi, uygulanmadı.

### Maliyet
- Model/API ücreti: 0 (sağlayıcı `manual`). Tarama 4 sorgu; doğrulama: Crossref 59, DOAJ 91, OA 30 istek.
- Sayfa kontrolü: 18 aday, 38 yeni istek, 1 önbellek.
