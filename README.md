# Afet Sonrası Baz İstasyonu Onarım Ekibi Görev Planlama

Afet sonrasında hizmet dışı kalan baz istasyonlarına sınırlı sayıdaki teknik ekibin hangi sırayla
gönderileceğine karar veren, harita destekli karar destek prototipi.

🔗 https://afet-iletisim.streamlit.app/

![Uygulama arayüzü](docs/screenshot.png)

## Problem

Yaygın müdahale biçimi "en yakın arızaya git" veya "bildirim sırasına göre git" şeklinde. Bu
yaklaşımlar istasyonun kaç kişiye hizmet verdiğini, hastaneye yakınlığını veya komşu istasyondan
kısmi kapsama alıp almadığını hesaba katmıyor. Uygulama bu ölçütleri aynı karar yapısında
değerlendiriyor.

## Yöntem

1. **Öncelik puanı** — nüfus, kritik tesise yakınlık ve alternatif kapsamanın yokluğu ortak ölçeğe
   taşınıp ağırlıklı toplanır
2. **Ekiplere dağıtım** — coğrafi yakınlığa göre, iş yükü dengesi gözetilerek
3. **Sıralama** — ekip içinde *öncelik ÷ onarım süresi* azalan (WSPT kuralının uyarlaması),
   ardından rota içi yerel iyileştirme

Göstergeler: nüfus ağırlıklı kesinti süresi · kritik tesis geri dönüşü · 8 saatte geri dönen nüfus ·
planın bitişi · ekip yük farkı.

## Kullanım

Sol panelden afet senaryosu, ekip sayısı, yol kapanma oranı ve planlama yöntemi seçilir. CSV
yüklenmezse İstanbul için temsili veri kullanılır.

<!-- app.py'daki gerçek sütun adlarıyla değiştir -->
CSV sütunları: `istasyon`, `ilce`, `enlem`, `boylam`, `nufus`, `hasar`, `onarim_dk`, `kritik_km`,
`alt_kapsama`

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Varsayımlar

- Seyahat süreleri kuş uçuşu mesafe ve sabit ortalama hızla hesaplanır; gerçek yol ağı kullanılmaz
- Yol kapanması, etkilenen istasyonlara varışın katsayıyla cezalandırılması şeklinde modellenir
- Onarım süreleri deterministik; belirsizlik senaryo seçimiyle ele alınır
- Plan statik çözülür, sezgisel yöntem kesin en iyiyi garanti etmez

Gerçek veriye geçiş için: OpenCellID (konum), TÜİK (nüfus), OpenStreetMap (kritik tesis, yol ağı).

## Proje

TÜBİTAK 2209-A kapsamında hazırlanan *Afet Sonrasında Haberleşme Altyapısının Yeniden Devreye
Alınması için Onarım Ekibi Görev Planlama Modeli* önerisinin prototipidir.
TOBB ETÜ, Endüstri Mühendisliği.
**Kaynaklar:** Cavdaroglu vd. (2013), *Ann. Oper. Res.* 203, 279–294 · Dimez vd. (2026),
*Symmetry* 18(5), 781 · Matracia vd. (2022), *IEEE OJ-COMS* 3, 1177–1205.
