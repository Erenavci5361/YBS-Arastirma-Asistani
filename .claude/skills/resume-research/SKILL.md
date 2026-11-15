---
name: resume-research
description: Bu projede yarım kalan veya kaçırılan araştırma koşularını SQLite iş durumundan ve work/<run>/ kanıt dosyalarından okur, tamamlanmış aşamaları tekrarlamadan sıradaki aşamayı belirler ve uygun skill'e/komuta yönlendirir; insan onayı gereken yerde durur. Oturum başında, kesintiden sonra veya "kaldığım yerden devam" istendiğinde kullan.
when_to_use: Örnek istekler — devam et; kaldığımız yerden; durum ne; bekleyen iş var mı; bilgisayar kapanmıştı.
---

# resume-research

## Prosedür
1. `python -m ybs_asistan resume` — bekleyen iş yoksa "Bekleyen iş yok" de ve **dur** (boş döngü yok).
2. Her bekleyen koşu için `python -m ybs_asistan status` satırındaki `son=` ve `sıradaki=` aşamalarını al.
3. Kanıt dosyalarını yalnız varlık/boyut düzeyinde kontrol et (`ls work/<run>/`); içeriği gerekmedikçe okuma.
   Aşama → dosya eşlemesi: `src/ybs_asistan/cli.py` içindeki `ARTIFACTS`; akış tablosu: `docs/manuel-akis.md`.
4. Ham veri bütünlüğü: `python -m ybs_asistan verify-raw` — sorun varsa dur ve bildir.
5. Sıradaki aşamaya göre yönlendir:

| Durum / sıradaki | Yapılacak |
|---|---|
| `planned` → `searched` | `academic-search` skill'i (önbellek: değişmeyen sorgu yeniden gönderilmez) |
| `searched` → `screened` | `screen-papers` skill'i |
| `waiting_human` (→ `approved`) | **Dur.** `eleme.md` özetini ve panel yolunu göster; onayı kullanıcıdan bekle |
| `approved` → `fetched` ve sonrası | Henüz skill yok: `docs/manuel-akis.md` adımlarını izle, kullanıcıya bildir |
| `failed` | `status`'taki hata metnini göster; nedeni çözülmeden yeniden deneme |

## Kurallar
- Tamamlanmış aşamayı yeniden çalıştırma; `discover`/`enrich` önbelleği zaten tekrarı engeller, `--force` yalnız
  kullanıcı isterse.
- Kaçırılan günler: açılışta en fazla 1 koşu işlenir (`config/settings.example.toml` → `catchup_max_runs_per_start`).
  Zamanlama henüz etkin değil; kendiliğinden zamanlanmış görev başlatma.
- Kullanıcıya uzun çıktı değil: koşu no, aşama, sıradaki adım, varsa hata kesiti.
