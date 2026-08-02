# Afet İletişim Planlayıcısı

Bu küçük Streamlit prototipi, afet sonrasında hizmet dışı kalan temsili baz
istasyonlarını önceliklendirir ve teknik ekipler için bir görev sırası oluşturur.

## Özellikler

- Afet şiddeti, ekip sayısı ve yol kapanma oranı seçimi
- Nüfus, kritik tesis, hasar, alternatif kapsama ve ulaşılabilirlik temelli skor
- Dört basit müdahale yönteminin karşılaştırılması
- Ekip görevlendirme tablosu ve İstanbul haritası
- Nüfus ağırlıklı kesinti, kritik tesis geri dönüşü ve iş yükü KPI'ları
- Sonucun CSV olarak indirilmesi
- Kendi CSV verisini yükleme ve değerleri ekranda düzenleme

## Bilgisayarda çalıştırma

Python 3.10 veya daha yeni bir sürümle proje klasöründe:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Komut çalışınca tarayıcıda genellikle `http://localhost:8501` açılır.

## İnternette yayınlama

Dosyaları bir GitHub deposuna yükleyip Streamlit Community Cloud üzerinde
`app.py` dosyasını giriş noktası seçmek yeterlidir. Kaggle'dan bulunan uygun bir
CSV veri seti de uygulamadaki dosya yükleme alanından kullanılabilir; sütun
adlarının örnek veriyle aynı olması gerekir.

## Gerekli CSV sütunları

`station_id`, `district`, `latitude`, `longitude`, `population`,
`critical_facilities`, `damage_level`, `repair_hours`,
`alternative_coverage_pct`, `travel_time_min`, `road_risk`, `report_order`

## Akademik kapsam notu

Bu sürüm bir ders/proje demosudur. Şeffaf bir ağırlıklı skor ve liste çizelgeleme
sezgiseli kullanır. Araştırmada geliştirilecek nihai karma tamsayılı doğrusal
programlama modelinin yerine geçmez.
