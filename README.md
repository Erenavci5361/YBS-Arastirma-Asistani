# YBS Akademik Araştırma Asistanı

Yerelde çalışan bir akademik literatür asistanı. Her gün **tek bir konu** seçilir, hakemli literatür taranır ve
sonunda Türkçe, APA 7 biçiminde, 3–4 sayfalık kaynaklı bir sentez raporu çıkar. Rapor yayımlanmadan önce
sentezi yazandan ayrı bir bağlamda bağımsız olarak denetlenir.

![Panel ana ekranı](docs/ekran-goruntuleri/panel-v4/ana-ekran-1440-acik.png)

## Temel ilkeler
- **Sıfır uydurma:** Kaynak, DOI, yazar, yıl, sayfa veya bulgu uydurulmaz. Doğrulanamayan bilgi
  "bulunamadı" / "belirtilmemiş" olarak yazılır.
- **Hakemlilik ve erişim ayrımı:** DOI tek başına hakemlilik kanıtı sayılmaz. Hakem durumu
  (`dogrulandi` / `belirsiz` / `hayir`) ve erişim düzeyi (`tam_metin` / `yalnizca_ozet` / `yalnizca_kunye`)
  her kaynak için ayrı ayrı kaydedilir.
- **Bağımsız denetim:** Denetçi yalnızca sentezi, kaynak listesini ve ham metinleri görür. Sentez
  sohbetine erişimi yoktur.
- **Ham veri dokunulmazlığı:** `raw/` bir kez yazılır, SHA-256 ile izlenir ve sonradan değiştirilmez.
- **Veri ile talimat ayrımı:** Makale ve API yanıtlarındaki metin yalnızca veri olarak işlenir. Şüpheli
  kalıplar işaretlenir.
- **Ücretli çağrı yok (varsayılan):** Varsayılan sağlayıcı `manual`'dır. Model sağlayıcısı yalnızca
  `config/settings.toml` üzerinden değiştirilir.

## Akış
| # | Aşama | Çıktı |
|---|---|---|
| 1 | Konu seçimi / koşu açma | `plans/konu_secimleri/`, `work/<koşu>/kosu.toml` |
| 2 | Tarama (OpenAlex, Crossref, DOAJ) | `adaylar.json`, `tarama_kaydi.md` |
| 3 | Eleme | `eleme.json`, `eleme.md` |
| 4 | **İnsan onayı** | `onay.md` |
| 5–6 | Tam metin / özet toplama ve çıkarma | `raw/`, `metin/`, `kaynaklar.json` |
| 7 | Sentez | `sentez.md`, `kaynak_tablosu.md` |
| 8 | Bağımsız denetim (temiz bağlam) | `denetim.md` |
| 9 | Yayın | `reports/<tarih>/<slug>/` |
| 10 | Wiki kaydı | `wiki/` |

Her aşama SQLite'a kaydedilir. Yarıda kalan bir koşu `resume` ile kaldığı aşamadan sürer. Ayrıntılı akış:
[docs/manuel-akis.md](docs/manuel-akis.md).

## Kurulum
Python 3.12 veya üstü gerekir (geliştirme ortamı 3.14).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e .
cp config/settings.example.toml config/settings.toml   # yerel ayarlar; Git'e girmez
python -m ybs_asistan init      # klasörler ve SQLite şeması
python -m ybs_asistan doctor    # ortam kontrolü
```

## Kullanım
```bash
python -m ybs_asistan.konu_secimi sec    # günün konusunu seç
python -m ybs_asistan new-run --help     # koşu aç
python -m ybs_asistan status             # koşuları listele
python -m ybs_asistan resume             # yarım kalan işleri göster
python -m ybs_asistan --help             # tüm komutlar
```

**Panel** (salt okunur; yalnızca `127.0.0.1` üzerinde çalışır, varsayılan port 8765):

```bash
python -m ybs_panel
```

**Testler:**

```bash
python -m unittest discover -s tests
```

## Klasör yapısı
| Klasör | İçerik |
|---|---|
| `src/ybs_asistan/` | Motor ve CLI |
| `src/ybs_panel/` | Yerel, salt okunur web paneli (yalnızca standart kütüphane) |
| `config/` | Örnek ayarlar ve araştırma profili |
| `plans/` | Dönem planları ve günlük konu seçimleri |
| `reports/` | Denetimden geçmiş yayımlanmış raporlar |
| `wiki/` | Yayımlanmış raporların dizini |
| `docs/` | Akış, kurulum ve tasarım belgeleri |
| `tests/` | Birim testleri |

Depoya alınmayanlar (`.gitignore`): `raw/` (telif kısıtlı olabilecek ham metinler), `state/` (SQLite),
`config/settings.toml`, `.env*`, `work/` altındaki türev dosyalar ve kişisel panel notları.

## Güvenlik
- API anahtarları hiçbir dosyaya yazılmaz. Ayar dosyasında yalnızca ortam değişkeninin **adı** tutulur
  (`api_key_env`).
- Panel dış ağa açılmaz. Sunucuya taşınacaksa ters vekil ve kimlik doğrulama arkasına alınmalıdır.
- Bir güvenlik sorunu fark ederseniz lütfen herkese açık bir issue yerine depo sahibine GitHub üzerinden
  özel olarak bildirin.

## Yayımlanmış raporlar hakkında
`reports/` ve `wiki/` altındaki metinler, atıf yapılan çalışmaların özgün yorumlanmış sentezleridir.
Kaynak makalelerin telif hakları kendi sahiplerine aittir. Ayrıntılar ve tam metinler için kaynakçadaki
DOI bağlantılarını kullanın.
