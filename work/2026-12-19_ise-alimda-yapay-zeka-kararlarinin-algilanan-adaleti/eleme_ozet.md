## Eleme özeti (koşu #12, v1)

**Araştırma sorusu:** Aday ve yöneticilerin algoritmik işe alım kararlarını algılanan adalet açısından nasıl
değerlendirdiğini ve bunu hangi etmenlerin (şeffaflık, insan denetimi) değiştirdiğini ampirik çalışmalar nasıl
raporluyor? (Seçim kaydı `plans/konu_secimleri/2026-12-19.json`; `kosu.toml` içinde SHA-256 ile bağlı.)

Kararlar yalnız künye ve özete dayanır ("(özete göre)"). Tam metinler bu aşamada okunmadı. Hakem durumu dergi
düzeyindedir. **Liste onaylanmadı. `approve` kullanıcıya aittir.**

Grup adları önceki koşularla uyumlu: `dogrudan_ssbi` = işe alımda algoritmik/yapay zekâ kararlarının algılanan
adaletini aday veya yönetici örnekleminde ölçen ampirik çalışma; `genel_bi` = işe alım dışı algoritmik karar adaleti,
insan denetimi veya aday güveni üzerine ampirik çalışma; `kuramsal` = derleme ve kavramsal çerçeve.

### Sayılar
- Havuz: 33 aday · Dahil önerisi: 4 · İnsana Sor: 14 (öncelik 1: 1, öncelik 2: 6, öncelik 3: 7) · Hariç: 15
- Kural dışı (eleyici) karar: 1 — **A11** K5 İnsana Sor önerisinden Dahil'e alındı: araştırma sorusu yöneticilerin
  değerlendirmesini de kapsıyor; İK uygulayıcılarının bakışını veren tek nitel çalışma, hakem politikası doğrulandı,
  tam metin var. Algılanan adaleti ölçmez; destekleyici rolde.

### Önerilen set (Dahil, 4)
| No | Künye | Rol | Hakem | Erişim | Neden |
|---|---|---|---|---|---|
| A21 | Baumler ve Piercy (2025), *Media Psychology* | çekirdek | dolaylı | tam metin (ön baskı) | ABD, 246 yetişkin, deney: karar kaynağı × sonuç × süreç açıklaması → algılanan adalet; algoritmada "önyargı giderme" açıklaması ters etki |
| A01 | Ilham (2025), *Int. J. Business Law and Education* | çekirdek | doğrulandı | tam metin | 350 başvuru sahibi, anket, regresyon: algılanan adalet işe alım kabulünün en güçlü yordayıcısı |
| A16 | Hilliard, Guenole ve Leutner (2022), *Frontiers in Psychology* | derleme | doğrulandı | tam metin | Yedi çalışmanın (1.300+ katılımcı) aday usul adaleti algısı derlemesi; davranışsal kontrol ve sosyal bulunuşluk |
| A11 | Khalil (2025), *Strategic Leadership and Business Management J.* | destekleyici | doğrulandı | tam metin | Pakistan yazılım sektörü, İK uygulayıcılarıyla nitel çalışma; hibrit model, insan denetimi |

### Öncelik-1 İnsana Sor
| No | Künye | Kural | Neden |
|---|---|---|---|
| A14 | Rajput vd. (2026), *Asian J. Management and Commerce* | K2 | Özet kaydı yok; başlık adalet, güven ve aday deneyimi. Hakem politikası doğrulandı, kimliği doğrulanmış tam metin var. Tam metin okunursa çekirdek aday olabilir. |

Öncelik 2'de dikkat çekenler: **A17** (Nijerya, prim kararlarında yapay zekâ × açıklama vinyet deneyi; işe alım değil,
hakem belirsiz, özette "N = [400]" şablon kalıntısı), **A13** (Pakistan, 390 işe alım çalışanı; YZ okuryazarlığı → etik
ses; insan denetimine ilişkin, hakem belirsiz), **A23** (çok disiplinli derleme; dayanak yalnız dergi beyanı, K5b),
A06 (kavramsal çerçeve; A08 ile aynı özet, mükerrer kuşkusu), A18 ve A19 (kavramsal yönetişim çerçeveleri).
Öncelik 3 (özetsiz): A27 (hakem politikası var, tam metin var), A10, A12, A20, A22, A29, A31.

### Kanıt sınırları
- **Çekirdek kanıt çok az:** Algılanan adaleti doğrudan ölçen hakem dayanaklı birincil çalışma yalnız iki (A01, A21).
  A16 derleme olduğundan birincil sayılmaz. Profil hedefi (en az 6 birincil) karşılanmıyor; zayıf kaynakla
  doldurulmadı.
- **Yönetici bakışı:** Yalnız A11 (nitel, İK uygulayıcıları) ve öncelik-2'deki A13; yöneticilerin algoritmik kararları
  adalet açısından değerlendirmesini ölçen nicel çalışma havuzda yok.
- **Şeffaflık/insan denetimi:** Doğrudan manipüle eden yalnız A21 (açıklama ve karar kaynağı). A15 (açıklanabilir YZ ve
  insan döngüde mimarileri) depo kaydı olduğu için K3 ile hariç.
- **Hakem:** A21'in dayanağı dolaylı (yayıncı beyanı, dizin); kesin hakemli sunulmaz. A21 tam metni gönderilmiş
  sürüm/ön baskı; sayfa ve ifade dergi sürümünden farklı olabilir.
- **Tarama sınırı:** O01 yalnız 18 sonuç; O02 (kesişim) ve O03 (Türkçe) **0**. "applicant reactions", "procedural
  justice algorithm selection", "AI interview fairness perception" gibi kavramlar için ayrı sorgu yok; havuz küçük (33)
  ve aday tepkileri literatürünün önemli kısmı bu sorgularla yakalanmamış olabilir. Türkiye örneği yok.
- **Mükerrer:** A06/A08 (aynı başlık ve özet, farklı dergiler).
- **Şüpheli içerik:** talimat benzeri metin yok. A17 özetindeki "N = [400]" ve A15'in 2026 yayınında 2021–2026 beş yıllık
  veri bildirmesi kalite işaretidir; ikisi de önerilen sette değil. API 'notice' alanları veri olarak kaydedildi, uygulanmadı.

### Maliyet
- Model/API ücreti: 0 (sağlayıcı `manual`). Doğrulama: Crossref 28, DOAJ 43, OA 17 istek.
- Sayfa kontrolü: 19 aday, 51 yeni istek, 0 önbellek.
