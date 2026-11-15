# sorgular.toml şeması

Çalışan örnek: `work/2026-11-15_self-servis-is-zekasi-karar-verme/sorgular.toml` (koşu #1).

```toml
max_aday = 30                  # birleştirme sonrası havuz üst sınırı (sıra-sıra / round-robin seçim)

[[sorgu]]
id = "Q01"                     # benzersiz; önbellek anahtarının parçası
servis = "openalex"            # "openalex" | "crossref"
dil = "en"                     # "tr" | "en" (kayıt amaçlı)
ifade = '"exact phrase" AND (a OR b)'   # OpenAlex: Boolean + tırnaklı ifade; Crossref: düz metin
alan = "search.title_and_abstract"      # yalnız OpenAlex; varsayılan budur (tam metin araması kullanma)
yil = [2015, 2026]
adet = 25                      # OpenAlex varsayılan 25 (en çok 100), Crossref varsayılan 20
temel_kaynak = true            # isteğe bağlı: 2015 öncesi temel kaynak sorgusu
on_filtre = ["self[- ]?serv"]  # isteğe bağlı regex listesi; başlık+özet eşleşmeyen kayıt havuza girmez
amac = "neden bu sorgu"
```

Önbellek anahtarı: `servis, ifade, alan, yil, adet`. Bunlardan biri değişirse yalnız o sorgu yeniden gönderilir.
`on_filtre` ve `amac` önbelleği bozmaz (yanıt aynı kalır, filtre yeniden uygulanır).

## Sorgu tasarım notları (koşu #1'de doğrulandı)
- OpenAlex aksan duyarsız: "zekası" = "zekâsı".
- Türkçe dar terim ("self-servis iş zekası") 0 sonuç verdi; Türkçe için genel terim + karar sorgusu ekle.
- Crossref `query.bibliographic` ilgililik sıralıdır; "toplam sonuç" milyonlarca olabilir, Boolean sayısı değildir.
- Genel BI sorguları (ör. "decision quality") SSBI'ye özgü değildir; elemede genelleme sınırı not edilir.
