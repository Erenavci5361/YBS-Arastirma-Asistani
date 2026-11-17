# onay.json — yapılandırılmış kaynak onay kaydı (sürüm 1)

`work/<run>/onay.json`, insanın onayladığı kaynakları ve kullanım durumlarını makinece okunur biçimde tutar.
`onay.md` insan onayı kapısı olarak kalır (`approve` komutu yalnız onu arar); `onay.json` onun yerine geçmez.
Kararlar `onay.md` serbest metninden **otomatik çıkarılmaz**; insan bu dosyayı ayrıca yazar.

```json
{
  "surum": 1,
  "kararlar": [
    {"aday_no": "A24", "durum": "kullanildi"},
    {"aday_no": "A25", "durum": "kullanildi_yalniz_baglam"},
    {"aday_no": "A81", "durum": "cikarildi"}
  ]
}
```

- `surum`: yalnız `1`.
- `kararlar[].aday_no`: `adaylar.json` içinde var olan kimlik; yinelenemez.
- `kararlar[].durum`: dahil → `kullanildi`, `kullanildi_dusuk_guven`, `kullanildi_yalniz_baglam`;
  hariç → `cikarildi`, `haric` (değerler `synthesis.py` ile aynı).
- Başka alan kabul edilmez. En az bir dahil karar gerekir.
- **Listede olmayan kaynak onaylı sayılmaz.**

Doğrulayıcı: `ybs_asistan.approval.load_approval(run_dir)` (ağsız, yazmaz). Her ihlal `ApprovalError` verir;
kısmi kabul yoktur. Erişim düzeyi (`tam_metin`/`yalnizca_ozet`/`yalnizca_kunye`) burada değil, fetch-extract
aşamasında yerel dosyalardan belirlenir.
