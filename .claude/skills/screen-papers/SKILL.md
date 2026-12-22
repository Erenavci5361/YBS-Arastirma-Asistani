---
name: screen-papers
description: Bu projede aday havuzunun tamamını (work/<run>/adaylar.json) araştırma sorusuna göre önce ağ çağrısı yapmadan gerekçeli uygunlukla değerlendirir, doğrudan SSBI / genel BI / kuramsal kanıtı ayırır, kural tabanlı Dahil / Hariç / İnsana Sor önerisini sabit kimlik ve karar geçmişiyle kaydeder, tek tabloluk kaynak_inceleme.md raporunu üretir ve insan onayı kapısında durur. academic-search sonrasında kaynak seçimi veya yeniden eleme istendiğinde kullan.
when_to_use: Örnek istekler — adayları ele; kaynak seç; dahil/hariç kararı ver; eleme gerekçesi yaz; hangi makaleler uygun; kaynak seçimini iyileştir.
---

# screen-papers

Model içerik uygunluğunu yazar. Kaynak türü, hakem durumu ve erişim düzeyi betikten gelir; değiştirme.

## Girdiler
- `work/<run>/adaylar.json` (tüm havuz), araştırma sorusu ve alt boyutları.
- Ölçütler ve şemalar: [references/eleme-olcutleri.md](references/eleme-olcutleri.md) — yazmadan önce oku.

## Prosedür
1. **Ağsız uygunluk (tüm kayıtlar):** adayları kısa biçimde yazdır (no, yıl, yayın yeri, başlık, özetin ilk ~300
   karakteri), gerekirse yalnız ilgili kaydın özetini aç; `work/<run>/uygunluk.json` yaz.
   - Gerekçe yalnız künye + özete dayanır; "(özete göre)". Özette olmayan yöntem/örneklem/bulgu yazma.
   - Özet yoksa veya geçersizse `dayanak` bunu söyler; başlıkla kesin karar verme.
   - Genel BI'yı `genel_bi` olarak ayır; SSBI bulgusu gibi yazma. Kopya/mükerrer özetleri `not` ile işaretle.
2. Doğrulama (`academic-search` 4. adım): `enrich` ve `check-pages` yalnız yüksek/orta/belirsiz kayıtlara.
3. `python -m ybs_asistan assess <id>` → `degerlendirme.json` (kaynak türü, hakem dayanağı/belirsizliği, erişim,
   kural önerisi K1–K6) ve `adaylar.json` hakem/erişim alanları.
4. `eleme.json` yaz: öneriyi al, kural dışı kararı gerekçeyle yaz (`kural: "eleyici"`); Dahil'e `rol`, İnsana Sor'a
   `oncelik`; önceki karar farklıysa eski karar + eski gerekçe `gecmis`e.
   `kosu.toml [kuram]` varsa her Dahil kaydına `kuram_iliskisi` ekle: `kurami_kullanir` / `kurami_sinar_veya_genisletir`
   / `kuram_disi_dogrudan_kanit` / `kuram_temeli` (özete göre); kuram temeli kaynak birincil çalışma sayısına katılmaz.
   **Öncelik (kullanıcı kararı 2026-12-23):** önce kuramı kullanan/sınayan çalışmalar, sonra kuram dışı doğrudan kanıt;
   aynı uygunlukta yeni olan (2023–2026) öne geçer. Önerilen setin çoğunluğu kuram temelli olmalı; değilse nedeni
   `eleme_ozet.md` kanıt sınırlarında yazılır (kota için zayıf kuram temelli kaynak alınmaz).
   Onay sonrası sentezden önce `work/<run>/kavram_matrisi.md` (kuram yapıları × kaynak) çıkarılır
   (`docs/akademik-yazim-rehberi.md` §2).
5. `work/<run>/eleme_ozet.md`: önerilen set, öncelik-1 İnsana Sor, **kanıt sınırları** (alt boyut kapsamı, SSBI'ye özgü
   olmayan kanıt, erişim, 0 sonuçlu sorgular = taramanın sınırı), maliyet.
6. `python -m ybs_asistan render <id>` → `adaylar.md`, `eleme.md`, `kaynak_inceleme.md` (tek tablo).
7. Aşamaları kapat: `advance <id> searched` ve `advance <id> screened` → durum `waiting_human`.
8. Kullanıcıya: kısa sayılar, önerilen liste, öncelik-1 İnsana Sor, tablo yolu. Tabloyu sohbete dökme. **Burada dur.**

## Durma koşulları ve yasaklar
- Onay (`approve`) yalnız kullanıcı `onay.md` yazdıktan/onay verdikten sonra; kendiliğinden onaylama.
- 5–8 öneri kota değildir: uygun kaynak azsa sayı düşük kalır ve nedeni kanıt sınırlarında yazılır.
- `belirsiz` hakem durumundaki kaynak "hakemli" diye sunulmaz; Dahil'e alınmaz. `dogrulandi` dergi düzeyidir.
- Sentez yazma; sentez ayrı akıştır (henüz skill'i yok).
- Yeniden eleme yalnız `adaylar.json`, ölçütler veya kullanıcı itirazı değiştiğinde; geçmiş kayıt silinmez.
