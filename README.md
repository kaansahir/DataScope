# DataScope — Otomatik Veri Analizi Platformu

## Kurulum

```bash
# 1. Bağımlılıkları yükle
pip install -r requirements.txt

# 2. Veritabanını oluştur
python manage.py migrate

# 3. Çalıştır
python manage.py runserver
```

## Kullanım
1. http://127.0.0.1:8000 adresine git
2. Kayıt ol veya giriş yap
3. CSV / Excel dosyası yükle
4. Otomatik analizi incele

## Özellikler
- Otomatik içgörü üretimi (6 farklı analiz tipi)
- Akıllı grafik seçimi (çizgi / bar / pasta)
- Veri kalite skoru (0-100)
- Sütun bazlı istatistikler
- Yönetici özeti
- Aykırı değer tespiti
- Korelasyon analizi
