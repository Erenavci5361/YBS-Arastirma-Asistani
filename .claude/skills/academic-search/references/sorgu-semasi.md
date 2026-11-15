# sorgular.toml şeması

Çalışan örnek: `work/2026-11-15_self-servis-is-zekasi-karar-verme/sorgular.toml` (koşu #1).

```toml
# max_aday KULLANILMAZ (v2): tüm tekil kayıtlar havuzda tutulur ve değerlendirilir.

[[sorgu]]
id = "Q01"                     # benzersiz; önbellek anahtarının parçası
servis = "openalex"            # "openalex" | "crossref"
dil = "en"                     # "tr" | "en" (kayıt amaçlı)
ifade = '"exact phrase" AND (a OR b)'   # OpenAlex: Boolean + tırnaklı ifade; Crossref: düz metin
alan = "search.title_and_abstract"      # yalnız OpenAlex; varsayılan budur (tam metin araması kullanma)
yil = [2015, 2026]
adet = 100                     # OpenAlex en çok 100 (çağrı başı maliyet aynı; 25 ile sonuçlar kesilir), Crossref 20
ek_filtre = "authorships.institutions.country_code:TR"   # isteğe bağlı ek OpenAlex filtresi
temel_kaynak = true            # isteğe bağlı: 2015 öncesi temel kaynak sorgusu
on_filtre = ["self[- ]?serv"]  # isteğe bağlı regex listesi; başlık+özet eşleşmeyen kayıt havuza girmez
amac = "neden bu sorgu"
```

Önbellek anahtarı: `servis, ifade, alan, yil, adet, ek_filtre`. Bunlardan biri değişirse yalnız o sorgu yeniden
gönderilir. `on_filtre` ve `amac` önbelleği bozmaz (yanıt aynı kalır, filtre yeniden uygulanır).

Girdisi değişen sorgunun eski kaydı `tarama_kaydi.json → onceki_sorgular` listesine taşınır; eski ham yanıttaki
kayıtlar havuzdan düşmez (`found_via: Qxx@onceki`). Kimlikler `kimlik_kaydi.json` içinde sabittir (yalnız eklenir,
yeniden atanmaz).

## Sorgu tasarım notları (koşu #1'de doğrulandı)
- OpenAlex aksan duyarsız: "zekası" = "zekâsı".
- Türkçe dar terim ("self-servis iş zekası") 0 sonuç verdi. Geniş varyasyonlar ("kendi kendine", "analitik",
  "Power BI" + ülke filtresi) çok gürültülü (koşu #1: 39 kayıttan 1 ilgili). 0 sonuç = bu taramanın sınırı, boşluk değil.
  DergiPark/TR Dizin bağlayıcısı yok; elle arama önerilir.
- OpenAlex sonuç sayısı aynı gün değişebilir (koşu #1: Q02 75→73).
- Crossref `query.bibliographic` ilgililik sıralıdır; "toplam sonuç" milyonlarca olabilir, Boolean sayısı değildir.
- Genel BI sorguları (ör. "decision quality") SSBI'ye özgü değildir; elemede genelleme sınırı not edilir.
