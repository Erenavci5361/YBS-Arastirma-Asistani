# Ortam incelemesi ve kurulum (2026-11-15)

## Bulunanlar
| Araç | Durum | Not |
|---|---|---|
| Python | 3.15.0 (varsayılan), 3.14 de kurulu | `tomllib`, `sqlite3` (SQLite 3.53.4), `zoneinfo` + `tzdata` çalışıyor |
| pip | 26.2.1 | |
| venv | var | |
| Git | 2.56.0 | `user.name` / `user.email` tanımlı |
| Node.js | 24.22.0 | Bu projede gerekmiyor |
| uv | yok | İsteğe bağlı |
| sqlite3 CLI | yok | Gerekmez; Python modülü yeterli. İncelemek için isteğe bağlı (DB Browser for SQLite vb.) |
| pandoc | yok | Aşama 3'te rapor → DOCX/PDF için isteğe bağlı |

Genel (global) Python ortamında `requests`, `pypdf`, `fastapi`, `uvicorn`, `pandas` kurulu; ancak proje
bunlara **global ortamdan** güvenmemeli.

## Kurulu proje ortamı (2026-11-15)
- `.venv` **Python 3.14.5** ile oluşturuldu (`.python-version`); proje `pip install -e .` ile kurulu.
- Tek çalışma zamanı bağımlılığı: Windows'ta `tzdata` (venv'de Europe/Istanbul saat dilimi için gerekli
  olduğu test sırasında görüldü). HTTP bağlayıcıları standart kütüphane (`urllib`) kullanır.

## Eksikler ve öneri (ilk inceleme)
- **Aşama 1 için ek bağımlılık yok.** Motor ve panel yalnız standart kütüphaneyle çalışır.
- Proje sanal ortamı önerilir (yerel ve VPS'de aynı davranış için):
  ```
  python -m venv .venv
  .venv\Scripts\activate          # Linux/VPS: source .venv/bin/activate
  pip install -e .                # Tam metin adımında: pip install -e ".[pdf]"
  ```
  `pip install -e .` setuptools'u PyPI'den indirebilir; kurmadan da `PYTHONPATH=src` ile çalışır.
- **Python 3.15 notu:** Çok yeni sürüm; bazı derlenmiş paketlerin (ör. PDF/ML kütüphaneleri) tekerleği
  gecikebilir. Sorun çıkarsa `py -3.14 -m venv .venv` kullanın. VPS için `requires-python >= 3.11`.
- Git deposu başlatıldı (`main`); `raw/`, `state/`, `.venv/`, `config/settings.toml`, `.env*` izlenmez.

## VPS'ye taşıma ilkeleri
- Tüm yollar `config/settings.toml` içinde ve göreli; kök `YBS_HOME` ortam değişkeniyle değişir.
- Durum tek SQLite dosyasında (`state/`), okunabilir içerik Markdown'da → `rsync` ile taşınabilir.
- Panel varsayılan `127.0.0.1`; VPS'de ters vekil (ör. Caddy/Nginx) + kimlik doğrulama arkasına alın.
- Zamanlama (Aşama 3): yerelde Windows Görev Zamanlayıcı, VPS'de systemd timer/cron; her ikisi de
  aynı `python -m ybs_asistan` komutunu çağırır. Açılışta en fazla 1 kaçırılmış koşu işlenir.

## Rehberden kesin bilgi olarak ALINMAYANLAR
`llm-wiki-mimari-rehberi.md` içindeki şunlar doğrulanmamış kabul edildi ve koda/ayara aktarılmadı:
- Model adları ve fiyatları (ör. "GPT-6 Astra/Luna", "Gemini 4 Argon", "Gemini 3.8 Flash", "JEV", "GLM 5.2"
  ve tablodaki cent tutarları). Ayar dosyasında model alanları boş bırakıldı.
- Başarı/maliyet yüzdeleri (%30→%95, %60 tasarruf, 10 kat/100 kat farklar, 2.149 vaka, 87 dakika vb.).
- Araç komutları (`claude plugin validate/enable/disable`, `codex exec` zaman aşımı, `/compact` davranışı).
- "130 satır" sınırı bir hedef olarak uygulandı, kanıtlanmış eşik olarak değil.
Alınan tasarım fikirleri: ham veri dokunulmazlığı, maliyet merdiveni, insan onayı kapısı, ayrı bağlamlı
denetçi, istem sözleşmesi, diskte durum kaydı, boş döngü filtresi, kısa talimat dosyaları.
