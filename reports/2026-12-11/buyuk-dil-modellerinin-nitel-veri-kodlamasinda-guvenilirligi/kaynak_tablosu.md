# Koşu #7 — Kaynak tablosu

Onaylı havuz 15 kaynaktır (`onay.md`, `onay.json`); onay kaydı değiştirilmedi ve yeni kaynak eklenmedi. Sentezde 15
kaynağın tamamı kullanıldı: 14'ü kanıt, 1'i (A10) yalnız bağlam. A415 kapsam derlemesidir; birincil çalışma sayısına
katılmaz. Tam metin konumları dosyadaki PDF sayfa sırasıdır. Özet satırlarında yöntem ve örneklem bilgisi yalnız özette
yazıldığı kadarıyla verildi. Hakem durumu bütün kaynaklarda dergi düzeyindedir; makaleye özgü hakem raporu görülmedi.
Bütün kaynakların dili İngilizcedir.

## Hakemlik dayanağı doğrulanan kaynaklar (dergi politikası sayfası)

| Kaynak | Yöntem ve bağlam | Kodlama türü | Temel bulgu (sentezdeki dayanak) | Erişim ve konum | Hakem durumu ve dayanak |
| --- | --- | --- | --- | --- | --- |
| A07 Hagan & Chavarga (2026) | Açık odak grubu veri seti; Braun-Clarke tematik analizi önce insan, sonra ChatGPT ile | Tümevarımsal / tematik | Kategori ve tema düzeyinde kısmi örtüşme; ChatGPT daha yüzeysel okuma; YZ yardımcı olarak, veriyle tanışmadan sonra | Tam metin; PDF s. 1, 16, 18 | Doğrulandı: derginin hakem politikası sayfası |
| A08 Gielens et al. (2026) | Hollanda temel gelir tweetleri (2014–2016) ve Alman emeklilik reformu haberleri (1993–2001); GPT-4 Turbo ve GPT-4 | Tümdengelimsel (önceden tanımlı argümanlar) | Yüksek doğruluk ve güvenilirlik; kesinlik ve duyarlılık çok daha düşük ve argümana göre değişken; alt kümenin elle doğrulanması önerisi | Tam metin; PDF s. 1, 15–16 | Doğrulandı: Journal of Social Policy (Cambridge) hakem sistemi sayfası; ERIH PLUS, JUFO 3 |
| A44 Bunt et al. (2025) | Üç görev (çevrim içi günlükler, Reddit diyalogları, NHS şikâyetleri); görev başına 1.500 elle kodlanmış örnek; GPT-4o | Tümdengelimsel (psikolojik metin sınıflandırması) | Anlamsal, yordayıcı ve içerik geçerliği güvenceye alındığında LLM geçerli kodlayıcı olabilir | Yalnız özet (yerel PDF kimliği doğrulanmadı) | Doğrulandı: Frontiers hakem süreci sayfası; DOAJ beyanı |
| A192 Halterman & Keith (2026) | Üç siyaset bilimi kod kitabı (protesto, siyasi şiddet, parti programları); 7–12 milyar parametreli açık modeller | Tümdengelimsel (kod kitabı) | Sıfır-atış F1 0,21–0,65; talimat ayarıyla veri setine göre değişen artış (0,53→0,82; bir sette +0,07; parti programlarında 0,38), ek maliyetle | Tam metin; PDF s. 1, 10, 14–15 | Doğrulandı: Political Analysis (Cambridge) hakem sistemi sayfası; ERIH PLUS, JUFO 3 |
| A195 Balt et al. (2025) | 38 yarı yapılandırılmış görüşme (intihar sonrası yakınlar); sunucuda LLAMA3, az örnekli | Tümdengelimsel | İkili görevde doğruluk 0,84, kappa 0,68; kayan pencerede 0,67; kodlar arası büyük değişkenlik; 4 ay yerine 8 gün | Tam metin; PDF s. 1, 7, 10 | Doğrulandı: Frontiers hakem süreci sayfası; DOAJ beyanı |
| A203 Hill et al. (2026) | Tek odak grubu dökümü; ChatGPT-5, Claude 4 Sonnet, QualiGPT ve kör insan analistler; uzman uzlaşısı ölçüt | Tümdengelimsel + tümevarımsal | Tümdengelimsel: ham uyum %93,5 (LLM) ve %92,7 (insan), ikisinde de κ 0,34, anlamlı fark yok, seyrek kodlar κ'yı düşürüyor. Tümevarımsal: yalnız bir model eşdeğerlik ölçütünü karşıladı (p = 0,043); konuşmacı ayrımında düşüş | Tam metin; PDF s. 1, 12 | Doğrulandı: PLOS Digital Health hakem süreci sayfası; DOAJ beyanı |
| A270 El-Gayar et al. (2025) | Giyilebilir cihaz kullanıcı yorumları; her yapı için 50 yorum; GPT-4.1-mini, bağlam içi öğrenme | Tümdengelimsel (kuramsal yapı kodlaması) | İnsan kodlu ölçütle ortalama κ 0,741 (üçlü); uzmanlar arası κ 0,876; doğruluk %90,2 | Tam metin; PDF s. 1, 5–7 | Doğrulandı: Issues in Information Systems çift kör hakem beyanı; DOAJ beyanı |
| A273 Dörfel & Ammoneit (2026) | Görüşme verisi; ChatGPT ile yinelemeli kod sistemi, içerik analizi çerçevesiyle karşılaştırma | Tümevarımsal | Eşleşen kodlarda yüksek anlamsal benzerlik, düşük genel Jaccard; alana özgü kodlamada yetersizlik | Yalnız özet (doğrulanmış yerel PDF yok) | Doğrulandı: MDPI hakem süreci sayfası; DOAJ beyanı |
| A313 Choi et al. (2026) | Çıkar grubu politika belgeleri; ince ayarlı LLM'ler, Upwork/MTurk kodlayıcıları, sıfır-atış LLM'ler | Tümdengelimsel (uzman kodlaması) | İnce ayarlı LLM'ler tüm alternatifleri geçiyor; kitle çoğunluk oyu en zayıf ince ayarlı modelin ~5 puan gerisinde | Tam metin; PDF s. 1, 7 | Doğrulandı: PSRM (Cambridge) hakem süreci sayfası; DOAJ beyanı |
| A356 Ornstein et al. (2025) | Siyaset bilimi metinleri; GPT-3 ve GPT-4 ile az örnekli istemler; önceden kayıtlı analizler | Tümdengelimsel (duygu, ölçekleme, konu modelleme) | Denetimli öğrenmeyi geçiyor; uzman ve kitle kodlamasıyla karşılaştırılabilir; üç adımlı doğrulama önerisi; RLHF modelleri aşırı emin; tekrarlanabilirlik sorunu | Tam metin; PDF s. 1, 15–16 | Doğrulandı: PSRM (Cambridge) hakem süreci sayfası; DOAJ beyanı |
| A415 Wang et al. (2026) — kapsam derlemesi | JBI çerçevesi, PRISMA-ScR; 2023–2025 arası 16 sağlık çalışması | Derleme | En sık ölçüt Cohen κ (0,40–0,82); LLM araştırmacı iş akışını güçlendiren araç; standardizasyon gereği | Yalnız özet | Doğrulandı: JMIR hakem süreci sayfası; DOAJ beyanı |
| A453 Pattyn (2025) | Pilot; 122 iş etkinliği satırı, altı önceden tanımlı kategori; ChatGPT 4 ve BARD; insan uzman ve uzman olmayan grupların kodlamaları önceki bir çalışmadan | Tümdengelimsel | YZ kodlayıcılarının kendi aralarındaki κ 0,48–0,77, insan gruplarının kendi içindeki en iyi değer 0,41 (insan ölçütüyle uyum değil); halüsinasyon gözlendi; kapsam sınırlı | Tam metin; PDF s. 1, 5–6 | Doğrulandı: dergi çift kör hakem beyanı |

## Hakemlik dayanağı dolaylı olan kaynaklar (dizin kaydı veya editoryal tarihler)

| Kaynak | Yöntem ve bağlam | Kodlama türü | Temel bulgu (sentezdeki dayanak) | Erişim ve konum | Hakem durumu ve dayanak |
| --- | --- | --- | --- | --- | --- |
| A03 Gilardi et al. (2023) | Dört tweet ve haber örneklemi (n = 6.183); ChatGPT, kitle çalışanları, eğitimli işaretleyiciler | Tümdengelimsel (işaretleme) | Sıfır-atış doğruluk kitle çalışanlarından ~25 puan yüksek; kodlayıcılar arası uyum daha yüksek; maliyet ~30 kat düşük | Yalnız özet | Dolaylı: editoryal tarihler ve ERIH PLUS/JUFO dizin kayıtları |
| A94 Ashwin et al. (2025) | Rohingya mültecileri ve Bengalli ev sahipleriyle görüşmeler | Tümdengelimsel (işaretleme) | LLM hataları görüşülen kişilerin özellikleriyle ilişkili; insan kodlarıyla eğitilen basit modeller daha az yanlı | Yalnız özet | Dolaylı: ERIH PLUS/JUFO dizin kayıtları |

## Yalnız bağlam (temel kaynak)

| Kaynak | Yöntem ve bağlam | Kullanım | Erişim | Hakem durumu ve dayanak |
| --- | --- | --- | --- | --- |
| A10 Lombard et al. (2002) | İletişim literatüründe 200 içerik analizi çalışmasının incelenmesi (1994–1998) | Kodlayıcılar arası güvenirliğin tanımı; yüzde uyumun gevşek bir indeks olması | Yalnız özet | Dolaylı: JUFO dizin kaydı |

## Künye notları
- A08 ve A192 için yıl PDF'teki sayı yılıdır (2026); API künyesinde 2025. A453 için PDF'teki sayı yılı 2025; API künyesinde 2024.
- A453'ün Crossref DOI'si (10.47852/bonviewjdsis4202964) PDF'teki DOI'den (10.47852/bonviewJDSIS42022964) farklıdır; kaynakçada Crossref kaydı kullanıldı.
- A270'in yazarları API kaydında yoktu; PDF'in ilk sayfasından alındı.
- A313 erken çevrim içi yayındır; cilt ve sayı PDF'te belirtilmemiş.
- A415'in iki yazar adının (盛雨潇, CHU Hongling) ad/soyad ayrımı künyede belirsizdir; olduğu gibi yazıldı.
