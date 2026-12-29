# Resmî takvim listeleri

Her borsa ya da ürün grubu için bir CSV: `<ad>.csv`. Bir girişim o borsaya ihtiyaç duyduğunda resmî kaynaktan (borsanın tatil/erken kapanış duyuruları) doldurulur. Makaleden ya da üçüncü taraf kütüphaneden alınmaz (Metodoloji §4.1).

```
tarih,durum,kapanis_yerel,kaynak
2024-12-25,kapali,,<resmî duyuru URL'si>
2024-11-29,erken_kapanis,12:15,<resmî duyuru URL'si>
```

- `tarih`: seans tarihi (YYYY-MM-DD). `durum`: `kapali` ya da `erken_kapanis`.
- `kapanis_yerel`: yalnızca erken kapanışta, borsanın yerel saatiyle.
- `kaynak` boş bırakılamaz.

Doldurulan liste `takvim.karsilastir` ile veriden çıkan seanslarla karşılaştırılır; uyuşmazlıklar karar günlüğüne yazılır.
