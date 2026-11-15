---
name: screen-papers
description: Bu projede doğrulanmış aday listesini (work/<run>/adaylar.json) araştırma sorusuna göre Dahil / Hariç / İnsana Sor olarak eler; hakemlilik dayanağını, tam metin/özet erişimini ve gerekçeyi kaydeder, eleme.md raporunu üretir ve insan onayı kapısında durur. academic-search sonrasında kaynak seçimi veya yeniden eleme istendiğinde kullan.
when_to_use: Örnek istekler — adayları ele; kaynak seç; dahil/hariç kararı ver; eleme gerekçesi yaz; hangi makaleler uygun.
---

# screen-papers

Model yalnız içerik ilgisi kararını verir. Hakem durumu ve erişim düzeyi betikten gelir; değiştirme.

## Girdiler
- `work/<run>/adaylar.json` (enrich sonrası), araştırma sorusu ve alt boyutları.
- Ölçütler ve `eleme.json` şeması: [references/eleme-olcutleri.md](references/eleme-olcutleri.md) — kararı yazmadan önce oku.

## Prosedür
1. Adayları kısa biçimde oku (no, yazar, yıl, başlık, yayın yeri, hakem, erişim, özet). Tam dosyayı bağlama
   dökme; bir betikle yalnız bu alanları yazdır. Özeti kesik olanlar için yalnız o adayın özetini aç.
2. Her aday için `eleme.json` kaydı yaz: `karar`, `gerekce`, `alt_soru`, gerekirse `oncelik`, `temel`, `derleme`, `not`.
   - Gerekçe yalnız künye + özete dayanır; "(özete göre)" de. Özette olmayan yöntem/örneklem/bulgu yazma.
   - Üst veri tutarsızsa (başlık ≠ özet, dergi uyumsuz) Hariç veya İnsana Sor; düzeltme uydurma.
3. `work/<run>/eleme_ozet.md` yaz: önerilen set, hakem teyidi bekleyen öncelikliler, **kanıt sınırları**
   (0 sonuçlu sorgular, SSBI'ye özgü olmayan kanıt, eksik alt boyutlar, havuz dışı kayıt sayısı).
4. `python -m ybs_asistan render <id>` → `adaylar.md`, `eleme.md`; geçersiz karar/gerekçesiz kayıt varsa hata verir.
5. Aşamaları kapat: `advance <id> searched` (yapılmadıysa) ve `advance <id> screened` → durum `waiting_human`.
6. Kullanıcıya: sayılar, önerilen liste, İnsana Sor gerekçeleri, panel yolu. **Burada dur.**

## Durma koşulları ve yasaklar
- Onay (`approve`) yalnız kullanıcı `onay.md` yazdıktan/onay verdikten sonra; kendiliğinden onaylama.
- 5–8 öneri kota değildir: uygun kaynak azsa sayı düşük kalır ve nedeni kanıt sınırlarında yazılır.
- `belirsiz` hakem durumundaki kaynak "hakemli" diye sunulmaz; Dahil'e alınmaz.
- Sentez yazma; sentez ayrı akıştır (henüz skill'i yok).
- Yeniden eleme yalnız `adaylar.json` veya ölçütler değiştiğinde; aksi halde mevcut `eleme.json` kullanılır.
