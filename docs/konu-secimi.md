# Ertesi gün konu seçimi (ilk dilim)

Kapsam: yalnız **konu seçimi ve kaydı**. Tarama, koşu açma ve zamanlama bu dilimde yoktur; zamanlanmış
görev kullanıcı açıkça istemeden kurulmaz. Ağ, model veya ücretli API çağrısı yapılmaz (`manual` sağlayıcı).

```
python -m ybs_asistan.konu_secimi sec                 # yarın (Europe/Istanbul) için otomatik seçim
python -m ybs_asistan.konu_secimi goster [--tarih T]  # kaydı göster
python -m ybs_asistan.konu_secimi belirle --baslik "..." --soru "..." --gerekce "..."   # kullanıcı kararı
python -m ybs_asistan.konu_secimi belirle --konu-id K12-veri-okuryazarligi-pano-yorumu --gerekce "..."
```

## Kayıt
`plans/konu_secimleri/<YYYY-MM-DD>.json` (okunabilir görünüm: aynı adlı `.md`). Bir tarih için tek kayıt.
Alanlar: `secim` (kaynak `otomatik`/`kullanici`, başlık, dar araştırma sorusu, gerekçe, plan konu kimliği,
anahtar sözcükler), `kullanici_kilidi`, `dayanaklar` (okunan dosyalar), `tekrar_kontrolu`, `elenen_tekrarlar`,
`acik_sorular` (eşleşen boşluk kesitleri), `erisilemeyen_kaynaklar`, `supheli`, `gecmis`.

## Okunan kaynaklar (yalnız veri)
| Kaynak | Ne okunur |
|---|---|
| `plans/donemler/D*.json` (yoksa `plans/plan_15gun.toml`) | Tamamlanmamış ilk dönemin `bekliyor` konuları = aday havuzu |
| `state/ybs.sqlite3` (salt okunur) | Önceki/yarım koşuların başlık ve anahtar sözcükleri |
| `wiki/index.md` → `wiki/raporlar/*.md` → `reports/.../rapor.md` | Başlık + yalnız "Ayrışan bulgular ve boşluklar" bölümü |
| `plans/konu_secimleri/*.json` (diğer tarihler) | Önceden seçilmiş/kullanıcının ayırdığı konular |
| `config/research_profile.toml` → `[konu_secimi].ek_kaynaklar` | Kullanıcının erişim verdiği not dosyalarının yalnız `bolumler` başlıkları (ör. Beyin kasası proje notu) |

Okunamayan her dosya (`dosya bulunamadı`, `okuma izni yok`, geçersiz JSON, istenen bölüm yok, kırık wiki
bağlantısı) `erisilemeyen_kaynaklar` listesine ve çıktıya yazılır. Talimat kalıbı içeren kesit (`safety.py`)
`supheli` olarak işaretlenir, puanlamaya katılmaz ve insana bildirilir.

## Seçim kuralı (açıklanabilir sezgisel)
1. Benzerlik: başlık+TR anahtar sözcükler ve EN anahtar sözcükler ayrı ayrı köklere indirgenir (ASCII, durak
   sözcük atılır, ilk 5 harf); Jaccard'ın büyüğü alınır. **≥ 0,40 tekrar** → aday elenir; aynı plan kimliği başka
   tarihte seçilmişse benzerlik 1,0. **0,15–0,40 kısmi örtüşme** → puan düşer, gerekçede yazılır.
2. Açık soru eşleşmesi: adayın bir anahtar ifadesinin tüm kökleri bir boşluk kesitinde geçerse (+1, en çok +2).
3. Ek kaynak notunda konu kimliği veya başlığı anılıyorsa +0,5. Eşitlikte plan sırası.
4. Uygun aday yoksa kayıt **yazılmaz**; "uygun konu bulunamadı" bildirilir (kota için zayıf konu seçilmez).

## Kullanıcı önceliği
- `belirle` mevcut otomatik kaydın yerine geçer, önceki seçim `gecmis`e yazılır, `kullanici_kilidi = true`.
- `sec` var olan kayda (kullanıcı veya otomatik) hiç dokunmaz: aynı tarih için ikinci seçim oluşmaz
  (ilk yazım `os.link` ile dışlayıcıdır; eşzamanlı çalıştırmada da tek kayıt kalır).
- Kayıt yokken o tarih için `new-run` ile koşu açılmışsa `sec` seçim kaydetmez, açık koşuyu bildirir (çıkış 0).
- Tüm yazımlar ve `goster` tarih başına kilit (`.<tarih>.lock`, O_EXCL) altında yapılır: oku-değiştir-yaz
  güncellemesi kaybolmaz, JSON ve `.md` aynı revizyonu (`revizyon`, "Kayıt revizyonu") gösterir. Kilit
  `KILIT_BEKLEME` (10 sn) içinde alınamazsa hiçbir şey yazılmaz.
- Seçim kaydı varken aynı tarihe farklı konuyla koşu açılırsa `sec`/`goster` açık koşuyu ve **ÇAKIŞMA**yı
  bildirir; kayıt değiştirilmez (`sec` çıkış 2). Yalnız büyük/küçük harf duyarsız tam başlığı aynı
  olan koşu çakışma sayılmaz; slug eşleşmesi yeterli değildir (slugify 60 karakterde keser).
- `.md` yazımı başarısız olursa CLI "Karar JSON'a KAYDEDİLDİ (revizyon N) … Markdown görünümü GÜNCELLENEMEDİ" der
  (çıkış 2); JSON yazılamazsa "Karar KAYDEDİLMEDİ" der (çıkış 1) ve mevcut kayıt aynen kalır. Sonraki
  `goster`/`sec` görünümü JSON'dan yeniden üretir; karar, geçmiş ve revizyon değişmez.
- Çıkış kodları: 0 tamam · 1 hiçbir şey kaydedilmedi/hata · 2 dikkat (çakışma veya görünüm yazılamadı).
- Kullanıcının seçtiği plan konusu ve başlığı diğer tarihlerin otomatik seçiminde "önceki konu" sayılır.
- Kullanıcı konusunun önceki konularla örtüşmesi yalnız **uyarıdır**; seçimi engellemez.

## Tasarım noktası 1 — `new-run` ile bağlantı (sonraki dilim)
Bu dilimde `cli.py` değiştirilmedi. Bağlantı şöyle planlandı:
- `new-run --secim <YYYY-MM-DD>`: başlık, slug, `--kw-tr/--kw-en` ve tarih seçim kaydından alınır; `--date`
  seçim tarihine eşitlenir. `kosu.toml` içine `arastirma_sorusu`, `secim_kaydi` yolu ve kaydın SHA-256'sı yazılır.
- Koşu açılınca seçim kaydına `kosu = {run_id, work_dir, kayit_sha256}` eklenir; kayıt o andan sonra donmuştur.
- Şimdilik elle: `python -m ybs_asistan new-run --title "<secim.baslik>" --kw-tr "<anahtar_tr ; ile>"
  --kw-en "<anahtar_en>" --date <tarih>`.

## Tasarım noktası 2 — araştırma başladıktan sonra konu değişikliği
- O tarih için DB'de koşu varsa (`new-run` aşama `planned`ı hemen tamamlar) `belirle` **reddedilir**; kayıt
  değişmez. Bu dilimde uygulanan ve test edilen davranış budur.
- `set-title` yalnız DB başlığını değiştirir; slug, `work/<run>/` klasörü, `kosu.toml`, sorgular ve adaylar eski
  konuya aittir. Bu yüzden konu değiştirme mekanizması **değildir**; yalnız aynı konunun başlık düzeltmesi içindir.
- Sonraki dilim önerisi: `belirle --yeni-kosu --gerekce ...` → eski koşu `fail_run` ile "kullanıcı konu değiştirdi"
  gerekçesiyle kapatılır (silinmez; `work/` ve `raw/` korunur), seçim kaydına `onceki_kosular` eklenir, yeni konu
  yeni slug ile `new-run --secim` üzerinden açılır. Onay kapısından (`approved`) sonra bu yol da kullanıcıdan
  açık ikinci onay ister.
