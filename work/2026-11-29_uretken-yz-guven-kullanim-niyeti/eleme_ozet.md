## Eleme özeti (koşu #2, pilot)

Araştırma sorusu: İş yerinde üretken yapay zekâ araçlarına duyulan güven, çalışanların kullanım niyetiyle nasıl
ilişkilidir? Kararlar künye + özete dayanır (ağsız uygunluk); hakem durumu dergi düzeyindedir.

Kanıt grubu kimlikleri koşu #1'den gelen tarihsel adlardır ve değiştirilmedi. Bu koşudaki anlamları:
`dogrudan_ssbi` = doğrudan kanıt (çalışan/profesyonel örneklemde üretken YZ'ye güven ile kullanım niyeti veya
kullanımı), `genel_bi` = genel bağlam (çalışan dışı örneklem veya üretken olmayan iş yeri YZ'si),
`kuramsal` = kuram/derleme/temel kaynak.

### Sayılar
- Havuz: 485 tekil kayıt (11 sorgu; 31 kayıtta özet yok).
- Ağsız uygunluk: 50 kayıt yüksek/orta/belirsiz → yalnız bunlara `enrich` + `check-pages --konumlar` yapıldı.
- Öneri (v2, 2026-11-30): **15 Dahil** (10 çekirdek, 3 destekleyici, 2 kuram), **28 İnsana Sor** (3 öncelik-1),
  442 Hariç. İlk sürüm: `surumler/v1_ilk_eleme/`.
- Kural önerisinden ayrılan kararlar `kural: "eleyici"` ve `not` alanında gerekçeli (15 kaynak üst sınırı,
  öğretmen kapsamı, karma örneklem).

### Kullanıcı kararı (2026-11-30)
- **A115 Dahil, A234 Hariç.** A234'ün sonuç değişkeni kullanım niyeti/kullanım değil ("YZ takdiri"). A115
  benimseme sonrası sürdürme niyeti, eğitim sektörü (K-12 öğretmeni), hakem doğrulandı ve tam metin ekliyor.
  Karar geçmişi her iki kaydın `gecmis` alanında. Henüz `approve` verilmedi.

### Önerilen set
- Çekirdek (10): A19, A64, A207, A216, A243, A378, A395, A417, A451, A483.
  Sonuç değişkeni: niyet A64, A207, A243, A395, A417, A483 · fiilî kullanım A19, A216 · ikisi A378, A451.
- Destekleyici (3): A17 (GenAI tavsiyesine güven), A115 (öğretmenlerde güven → sürdürme niyeti; eğitim sektörü),
  A290 (kullanıyor ama güvenmiyor; ayrışan).
- Kuram (2): A07 (otomasyona güven ve uygun dayanma; 2004, temel kaynak), A399 (LLM benimseme SLR + meta-analiz).

### Öncelik-1 İnsana Sor
- A77, A478, A481: uygunluk yüksek, hakem dayanağı bulunamadı (K6). Hakem kanıtı olmadan Dahil'e alınmadı.

### İnsan kararı gereken kapsam sorusu
- Öğretmen/öğretim üyesi örneklemi (11 kayıt) eğitim sektörü çalışanıdır. A115 kullanıcı kararıyla alındı; kalan
  10 kayıt (A63, A147, A167, A188, A204, A211, A220, A313, A383, A471) İnsana Sor'da. Son kontrole göre ölçüte
  uyanlar A220, A383, A63, A471; A211 mesleki bağlam belirsiz; A313 karma örneklem; A147, A204, A167, A188 hakem
  dayanağı belirsiz.

### Kanıt sınırları
- **Ayrışan bulgular:** Güvenin niyet/kullanım üzerindeki doğrudan etkisi tutarlı değil. A19 (anlamlı değil),
  A207 (diğer değişkenler girince özgün katkı yok), A478 ve A483 (yalnız dolaylı) ile A395, A417 ve A481 (güçlü
  doğrudan etki) arasında ayrışma var (özetlere göre).
- **Tasarım:** Çekirdek kanıtın büyük kısmı kesitsel anket ve PLS-SEM'dir. Nedensellik çıkarımı desteklenmez.
- **Erişim:** Dahil 15 kaynaktan 7'sinin yasal tam metni bulundu (A64, A115, A207, A378, A395, A399, A483);
  8'i yalnız özet. Özetten okunanlardan yöntem ayrıntısı veya sayfa türetilmeyecek.
- **Bağlam:** Örneklemler ağırlıkla gelişmekte olan ekonomilerden ve tek ülkelerden. Sektörler dağınık (BT,
  lojistik, tedarik zinciri, İK, kamu, tasarım). Bu havuzda eğitim dışı bir Türkiye iş yeri örneklemi görülmedi (Türkiye örneklemli kayıtlar sağlık kullanıcısı ve
  yükseköğretim okutmanları; A117, A480).
- **Tarama sınırları:** OpenAlex çağrı başı en çok 100 kayıt döndürür. Q01 (429), Q02 (2.029), Q03 (350),
  Q04 (774) ve Q11 (635) kesildi; Q11 iş bağlamıyla daraltılarak kesintiyi kısmen telafi etti. Q07 (Türkçe, iş
  yeri) 0 sonuç verdi: bu taramanın sınırıdır, araştırma boşluğu değildir. DergiPark/TR Dizin bağlayıcısı yok.
- **Uygunluk yöntemi:** 485 kaydın 89'u eleyici tarafından tek tek okundu (`uygunluk.json → okundu: true`).
  Diğerlerine başlık ve özette geçen kavramlara (üretken YZ, güven, niyet, iş bağlamı, öğrenci/sağlık/tüketici)
  göre gerekçe yazıldı; bu kayıtlar çoğunlukla öğrenci, tüketici veya hasta örneklemlidir.
- **Maliyet:** Ücretli çağrı yok. OpenAlex anahtarsız kullanım birimi 11 × 0,001 (tarama kaydında).
