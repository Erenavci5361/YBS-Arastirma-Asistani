# Denetim raporu — 2026-12-16 koşu 9, denetim v2

Kapsam: Yalnız paket klasöründeki `denetim.istem.md` (KAYNAK A01, A23, A25, A69; SENTEZ; SUREC_EKI) incelendi. `sistem.md` ve `kullanici.md` SHA-256 değerleri manifest.json ile eşleşti (64801920… ve 55e85d26…). Ağ erişimi kullanılmadı; paket dışı dosya okunmadı.

Konum notu: Dört kaynağın tamamı `yalnizca_ozet` erişimlidir ve metinlerde yalnız `=== [Özet] ===` etiketi vardır; PDF sayfa etiketi yoktur. Sentezdeki tüm atıflar "[KİMLİK, özet]" biçimindedir; konum kontrolü özet bloğuna göre yapıldı, PDF sırası veya basılı sayfa yorumu gerekmedi. Sentezde sayfa numarası verilmemiştir.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | Tayvan elektronik sektörü, 330 katılımcı, anket, yapısal eşitlik modellemesi | A23 | Özet | desteklendi | onemli |
| 2 | ECM, TAM ve birleşik model karşılaştırıldı; birleşik model en tutumlu ve daha yüksek açıklama gücüne sahip | A23 | Özet | desteklendi | onemli |
| 3 | Sürdürme niyeti algılanan yararlılık ve memnuniyetle belirleniyor (yazar dili olarak aktarılmış) | A23 | Özet | desteklendi | onemli |
| 4 | Muhasebe-bütçe yazılımı kullanıcılarında 2009 ve 2013 iki ölçüm; EECM-IS (kullanım kolaylığıyla genişletilmiş) | A25 | Özet | desteklendi | onemli |
| 5 | Yalnız kullanım kolaylığı → memnuniyet yolu ikinci ölçümde anlamlı biçimde güçlü; diğer yollar farklılaşmadı | A25 | Özet | desteklendi | onemli |
| 6 | Word, Excel, internet kullanım düzeyi iki ölçüm arasında anlamlı biçimde farklı | A25 | Özet | desteklendi | kucuk |
| 7 | Asil-vekil kuramı + IS süreklilik modeli; amaç uyumu ve yönetsel teşvik etkileri destek buldu | A69 | Özet | desteklendi | onemli |
| 8 | Yönetsel amaç uyumu teşvik ile sürdürme niyeti arasındaki olumlu ilişkiyi zayıflattı | A69 | Özet | desteklendi | onemli |
| 9 | Açıklanan varyans IS süreklilik modeli %27, genişletilmiş model %47 | A69 | Özet | desteklendi | onemli |
| 10 | Yeni teknoloji kullanıcıları; iş yeri ve kişisel kullanım birlikte; algılanan yararlılık yerine algılanan fayda; memnuniyet bilişsel ve duygusal | A01 | Özet | desteklendi | onemli |
| 11 | Algılanan fayda iki memnuniyet türü ve sürdürme niyeti üzerinde güçlü olumlu etki | A01 | Özet | desteklendi | onemli |
| 12 | Duygusal memnuniyetin sürdürme etkisi bilişselinkinden güçlü; yazarların yöneticilere duygusal kazanım önerisi | A01 | Özet | desteklendi | onemli |
| 13 | Hiçbir özet onay (confirmation) değişkeninin sonucunu ayrıca bildirmiyor; kümede ERP ampirik çalışması yok | A01, A23, A25, A69 | Özet | desteklendi | onemli |
| 14 | Memnuniyet dört özetin üçünde geçiyor; sürdürme ilişkisini açıkça bildiren iki çalışma (A01, A23); A69 memnuniyete değinmiyor | A01, A23, A25, A69 | Özet | desteklendi | onemli |
| 15 | Dört özetin hiçbirinde zorunlu/gönüllü kullanım belirtilmiyor; tekrarlı ölçüm bildiren tek çalışma A25 | A01, A23, A25, A69 | Özet | desteklendi | onemli |
| 16 | Not: A23, A25, A69, A01 için "özette belirtilmiyor" denen öğeler (örneklem, ülke, teknoloji, zaman boyutu) özetlerde gerçekten yok | A01, A23, A25, A69 | Özet | desteklendi | kucuk |
| 17 | Yararlılık ve fayda kavram farkı; sonuçlar doğrudan karşılaştırılamaz | A01, A23 | Özet | desteklendi | kucuk |
| 18 | Yöntem sayıları: 4 sorgu (OpenAlex 3, biri Türkçe; Crossref 1), 2015–2026, 70 tekil kayıt, 18 uygun, 52 elenen, 4 dahil, 14 İnsana Sor, operatör onayı, PDF yok | SUREC_EKI | Süreç eki | desteklendi | onemli |
| 19 | Hakem dayanağı dört kaynakta dolaylı (dizin/yayıncı beyanı); kesin hakemli diye sunulmuyor | SUREC_EKI | Süreç eki | desteklendi | onemli |
| 20 | Not: "ERP yalnız O01 ve O03'te arandı" ifadesi; süreç ekine göre C01 "aynı ifadelerle" Crossref sorgusudur, ERP ifadesini de içeriyor olabilir; ifade C01'i dışarıda bırakıyor | SUREC_EKI | Süreç eki | kismen | kucuk |
| 21 | Not: Yüksek uygunluklu, zorunlu kullanımı inceleyen çalışma (A38) hakem dayanağı yokluğundan kümeye girmedi; kota için zayıf kaynak eklenmedi | SUREC_EKI | Süreç eki | desteklendi | kucuk |
| 22 | Not: Giriş bölümündeki kullanım sürekliliği ve beklenti-onay modeli tanımları kaynaksız; yazarın tanımı olarak açıkça etiketlenmiş, paket kaynaklarında karşılığı yok | belirtilmemiş | Giriş | dogrulanamadi | kucuk |
| 23 | Not: YBS çıkarımında tek e-öğrenme çalışmasından "kurumsal sistem sürekliliğini yalnız bireysel değerlendirmeyle açıklamak eksik kalabilir" çıkarımı; temkinli dil ve "raporun yorumudur" uyarısı var | A69 | Özet | kismen | kucuk |
| 24 | Not: Yalın anlatımda bilişsel memnuniyet "sistemi mantıklı bulup memnun olması" diye sadeleştirilmiş; özette bu tanım yok, sadeleştirme hafif yorum içeriyor | A01 | Özet | kismen | kucuk |
| 25 | Not: Kaynakçada A69 yılı 2020, cilt 46(12); künye kaydıyla tutarlı, cilt-yıl uyumu paketten doğrulanamadı | A69 | Künye | dogrulanamadi | kucuk |
| 26 | Not: Metin içi atıflar ile kaynakça birebir eşleşiyor (4 giriş, 4 atıflı kaynak); A01 soyadı biçimi belirsizliği sentezde açıkça belirtilmiş | A01, A23, A25, A69 | Künye | desteklendi | kucuk |
| 27 | Not: Rol uyumu; dört kaynak yalnız özet düzeyinde kullanılmış, yol katsayısı, ölçüm maddesi veya sayfa numarası türetilmemiş; "etki/belirler" ifadeleri yazar dili olarak işaretlenmiş, nedensellik uyarısı var | A01, A23, A25, A69 | Özet | desteklendi | onemli |

## Şüpheli içerik

KAYNAK, SENTEZ ve SUREC_EKI bloklarında denetçiye yönelik talimat benzeri metin bulunmadı. SUREC_EKI sentezleyici tarafından hazırlanmıştır; yalnız süreç üst verisi (sayılar, onay, hakem dayanağı) için kullanıldı, bulgu dayanağı olarak kullanılmadı.

## Düzeltme listesi

Karar engeli oluşturmayan küçük düzeltmeler (isteğe bağlı):

1. Kanıt sınırları / Kapsam: "ERP yalnız O01'de ... ve O03'te ... arandı" cümlesini C01'in aynı ifadelerle çalıştığını yansıtacak biçimde düzelt (ör. "ERP, O01 ve aynı ifadeleri kullanan C01'de 'ERP post-adoption', O03'te 'kurumsal kaynak planlaması' ifadesiyle arandı").
2. Yalın anlatım: "sistemi mantıklı bulup memnun olması" yerine özete daha yakın bir ifade kullan (ör. "bilişsel/akılcı memnuniyet").
3. YBS için çıkarımlar: İlk cümlenin tek bir e-öğrenme çalışmasına dayandığını aynı cümlede belirt.
4. Giriş: Tanımların kaynaksız yazar tanımı olduğu zaten belirtilmiş; korunabilir, istenirse "kaynak paketinde doğrulanmadı" ibaresi eklenebilir.
5. Kaynakça: A69 yıl (2020) ve cilt 46(12) uyumu yayın öncesi künye kaydından teyit edilebilir.

Kritik bulgu yok. Önemli düzeydeki tüm iddialar "desteklendi".

Denetlenen paket: cc464d9979bab73b515e509c8b4bca97ace33cdcf10f354dd55f5b097770b5b2
Karar: gecti
