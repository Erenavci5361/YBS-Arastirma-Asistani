## Eleme özeti (koşu #6, v1)

> **Onay sonrası güncelleme (10 Aralık 2026):** Operatör önerilen 15 kaynağa A37'nin eklenmesini onayladı ("15 + A37").
> Kayıtlı karar artık **16 Dahil, 29 İnsana Sor, 181 Hariç**. A37'nin hakem durumu `belirsiz` kalıyor; düşük güvenli
> kanıt olarak kullanılır ve hakemli gibi sunulmaz. Onaylanan liste için `onay.md` ve `onay.json` dosyalarına bakın.
> Aşağıdaki metin onaydan önceki öneriyi anlatır.

**Araştırma sorusu:** Örgütlerde veri madenciliği/veri bilimi projelerinde CRISP-DM ve benzeri süreç modelleri nasıl
uyarlanmaktadır ve literatür bu uyarlamaları hangi başarı etmenleriyle ilişkilendirir?
(K03. Seçim kaydı `plans/konu_secimleri/2026-12-10.json`; `kosu.toml` içinde SHA-256 ile bağlı.)

Kararlar yalnız künye ve özete dayanır ("(özete göre)"). Tam metinler bu aşamada okunmadı. Hakem durumu dergi
düzeyindedir, makaleye özgü hakem kanıtı değildir. **Liste onaylanmadı. `approve` kullanıcıya aittir.**

Kayıtlı karar: **15 Dahil, 30 İnsana Sor, 181 Hariç** (226 aday).

Kanıt grubu ve rol kimlikleri tarihsel adlarını korur. Bu koşudaki anlamları:
- `dogrudan_ssbi` / `cekirdek_ssbi` = **çekirdek**. CRISP-DM'nin örgüt/proje düzeyinde uyarlanması, uygulanması ya da
  proje başarısı/başarı etmenleriyle ilişkisi ampirik olarak inceleniyor.
- `dogrudan_ssbi` / `destekleyici_ssbi` = CRISP-DM'nin bir sektöre/örgüte uyarlanması öneriliyor ve bir vakada
  gösteriliyor; başarı etmeni ölçümü sınırlı.
- `genel_bi` = CRISP-DM ile diğer süreç modellerinin (KDD, SEMMA, TDSP, ASUM-DM, OSEMN, çevik) doğrudan
  karşılaştırması, yeni süreç modelleri ve genel veri bilimi proje yönetimi.
- `kuramsal` / `tanim_kuram` = sistematik derleme, temel kaynak, kavramsal değerlendirme.

## Önerilen set (15 Dahil)
| Aday | Rol | Kısa gerekçe (özete göre) | Erişim |
|---|---|---|---|
| A21 | çekirdek | Çevik PY + CRISP-DM; büyük şirkette tedarik zinciri analitiği örgütsel uygulama vakası | özet |
| A39 | çekirdek | KDD + CRISP-DM + çevik çerçeve; bir kurumda üç proje; etkileşim ve yinelemenin başarıdaki rolü | özet |
| A109 | çekirdek | FIN-DM: finans sektörü için CRISP-DM uyarlaması; kuruluşta uzmanlarla tasarım/doğrulama | özet |
| A30 | destekleyici | DMME: mühendislik uygulamaları için CRISP-DM uzantısı (A02 ile mükerrer; dergi sürümü) | tam metin |
| A42 | destekleyici | DAPS: proje tanımı aşaması; 47 gerçek projede uygulama | özet |
| A84 | destekleyici | CRISP-DM'nin rol/iş birliği sınırlılıkları; örgüt düzeyinde veri iş akışı (maden işletmesi) | tam metin |
| A89 | destekleyici | Lojistik/bakım için CRISP-DM'ye veri yönetimi aşaması | tam metin |
| A133 | destekleyici | Sigortacılıkta yönetişim odaklı CRISP-DM uyarlaması, gerçek uygulama | özet |
| A139 | destekleyici | CRISP-DM + bilgi yaratma; analist–alan uzmanı sinerjisi, denetim kurumunda proje | özet |
| A111 | kuram/derleme | 207 yayınlık SLR: yöntemler çoğunlukla olduğu gibi; teknolojik ve örgütsel uyarlamalar | özet |
| A56 | kuram/derleme | Büyük veri bilimi projelerinin yürütülmesi SLR (68 çalışma); iş akışları çoğunlukla CRISP-DM uyarlaması | özet |
| A46 | kuram | CRISP-DM yirmi yıl sonra: hedef odaklı vs keşifsel projeler | özet |
| A67 | kuram/derleme | KOBİ'ler için KDD/SEMMA/CRISP-DM incelemesi (ulaştırma) | özet |
| A68 | kuram/derleme | Ağır ve hafif SDLC'lerin (KDD, SEMMA, CRISP-DM, ASUM, TDSP…) ISO/IEC 29110 ile karşılaştırması | özet |
| A08 | temel (2002) | Veri madenciliği süreci öğreticisi; CRISP-DM standardının tanıtımı | özet |

## Öncelik-1 İnsana Sor (yüksek uygunluk, hakem durumu belirsiz)
- **A01** — CRISP-DM + XP, e-ticaret şirketinde veri bilimi ekibi; ekibin %86'sı CRISP-DM uyguluyor (özete göre).
  Tam metin yasal açık erişimle indirildi. Dergi (European Journal of Electrical Engineering and Computer Science)
  için hakem dayanağı bulunamadı.
- **A05** — CRISP-DM'nin 16 uyarlanmış modelini inceleyen SLR; uyarlama örüntüleri (özete göre). Tam metin var.
  SBC Reviews on Computer Science için hakem dayanağı bulunamadı.
- **A37** — Kurumsal etmenler (kültür, teknolojik hazırlık, kaynak tahsisi) ve büyük veri bilimi proje başarısı;
  102 profesyonel (özete göre). Konuya en doğrudan cevap veren aday, ancak Journal of Computer and Communications
  için hakem dayanağı bulunamadı ve CRISP-DM'nin ölçülüp ölçülmediği tam metinde doğrulanmalı.

Öncelik-2 (14): A04, A13, A18, A33, A54, A57, A60, A80, A88, A90, A98, A100, A117, A167. Çoğu doğrudan model
karşılaştırması veya konferans bildirisi (A18, A57, A117, A167). A57 ve A98 eleyici kararıyla Dahil'den İnsana Sor'a
alındı (gerekçe `eleme.json → gecmis`). Öncelik-3 (13): özeti olmayan kayıtlar; özellikle **A07** (finans sektöründe
CRISP-DM uyarlama gereksinimleri, Data & Knowledge Engineering) ve **A03** (başlığı başarı etmenleri) kullanıcı
tarafından elle bakılmaya değer.

## Kanıt sınırları
- **Proje başarısı boyutu zayıf.** Proje başarısını/başarı etmenlerini doğrudan ölçen tek aday A37 ve hakem durumu
  belirsiz. Dahil setindeki çalışmaların çoğu CRISP-DM uyarlamasını önerip bir vakada gösteriyor; başarıyı sistematik
  ölçmüyor. Sentez "uyarlama örüntüleri" konusunda güçlü, "başarı etmenleri" konusunda sınırlı kalacaktır.
- **Erişim.** 15 Dahil'den yalnız 3'ü (A30, A84, A89) tam metin; diğerleri yalnızca özet. Özetten okunan kaynaktan
  yöntem ayrıntısı veya sayfa numarası türetilmeyecek. A21, A39, A46, A56, A109, A111 için yayıncı sayfaları 403
  döndü; kullanıcı kurumsal erişimle PDF sağlarsa erişim düzeyi yükselebilir.
- **Hakem durumu** Dahil setinin çoğunda dizin kaydına dayanan `dolayli`; dergi düzeyinde, makaleye özgü değil.
- **Tarama kesintisi.** O02 (uyarlama/vaka sorgusu) 363 sonucun ilk 100'ünü aldı; bu 100'ün 79'u yalnız bu sorgudan
  geldi ve büyük kısmı tek alan uygulaması çıktı. Kalan 263 kayıt taranmadı; bu taramanın sınırıdır.
- **Crossref ön-filtresi.** C02 (proje başarısı) ve C03 (Türkçe) sorgularında 20'şer kaydın hiçbiri CRISP-DM
  desenini taşımadı (0 kaldı). Bu bir araştırma boşluğu iddiası değil, servis ve sorgu sınırıdır.
- **Türkçe kapsam.** Türkçe sorgu (O06) 8 aday getirdi; hepsi CRISP-DM'yi yöntem olarak kullanan tek alan
  uygulaması. DergiPark/TR Dizin bağlayıcısı yok.
- **Tek alan uygulamaları.** 144 aday CRISP-DM'yi yalnız yöntem çerçevesi olarak kullanan tek alan uygulaması olarak
  `yok` işaretlendi. Bunların özetleri tümüyle okunmadı; başlık ve özetteki anahtar sözcük taramasıyla (başarı, proje
  yönetimi, örgüt, paydaş, uyarlama) ayrıldı. `uygunluk.json` içinde `okundu: false` ve not ile açıkça belirtildi.
- **Mükerrer.** A02 (Procedia CIRP) ve A30 (Applied Sciences) aynı DMME çalışması; dergi sürümü A30 tutuldu.
- **Doğrulama hataları.** A80 ve A153 için Crossref 404 (A153'ün DOI'si bir ResearchGate kaydı).

## Maliyet
- OpenAlex: 7 arama çağrısı × 0,001 $ = 0,007 $; anahtarsız kullanımda IP başına paylaşılan **ücretsiz günlük
  0,10 $ bütçeden** düşen kullanım payıdır, gerçek ödeme değildir (kalan günlük bütçe ilk çağrıda 0,099 $).
- Crossref, DOAJ ve sayfa kontrolleri ücretsiz; API anahtarı kullanılmadı.
