# Kitap Tavsiye

Okuduğun kitapları puanla, sana uyan yeni kitapları bul. Python ve [Flet](https://flet.dev) ile
yazıldı; aynı kod bilgisayarda, tarayıcıda ve telefonda çalışır.

| Ana sayfa | Kitap sayfası | Keşfet |
|---|---|---|
| ![Öneriler](docs/oneriler.png) | ![Kitap sayfası](docs/detay.png) | ![Keşfet](docs/kesfet.png) |

![Bilgisayarda](docs/masaustu.png)

## Özellikler

- **Kişiye özel öneri:** Her önerinin yanında nedeni yazar ("1984" gibi: distopya, toplum).
- **Okuma listesi:** Okuyacağım, okuyorum, okudum; okuma ilerlemesi, favoriler ve 1-5 arası puan.
- **Kapaklar:** Gerçek kapak bulunursa o, bulunmazsa kitaba özgü çizilmiş kapak.
- **Arama:** Türkçe karaktere takılmaz ("seker" yazınca "Şeker Portakalı" çıkar).
- **İnternette arama:** Google Books ve Open Library'den kitap bulup kitaplığına ekler.
- **Filtre ve sıralama:** Kategori, yıl, sayfa sayısı ve verdiğin puan.
- **Mağaza bağlantıları:** Kitabı altı mağazada aratır.
- **Dört renk teması**, her birinin koyu ve açık hâli, telefona ve geniş ekrana göre değişen menü.

## Çalıştırma

[uv](https://docs.astral.sh/uv/) kurulu olmalı.

```bash
uv run flet run            # bilgisayarda pencere olarak
uv run flet run --web      # tarayıcıda
uv run flet run --android  # telefonda Flet uygulamasıyla, kurulum yapmadan
uv run pytest              # testler
```

## Web ve iPhone

Uygulama <https://begumkutbay.github.io/kitap-tavsiye/> adresinde yayınlanır. iPhone'da Safari ile
açıp **Paylaş > Ana Ekrana Ekle** dersen simgesi ana ekrana gelir. `main` dalına her gönderimde site
kendiliğinden güncellenir. Python tarayıcının içinde çalışır; kitapların ve puanların yalnızca o
tarayıcıda saklanır.

## APK alma

GitHub'da **Actions > Test, web ve APK > Run workflow**. İş bitince APK, sayfanın altındaki *Artifacts*
bölümünde olur. `v2.0.0` gibi bir etiket gönderirsen APK kendiliğinden *Releases* sayfasına eklenir.

Kendi bilgisayarında: `uv run flet build apk`

> Bu APK denemek içindir. Kalıcı bir imza anahtarı tanımlanmadığı için yeni sürümü kurmadan önce
> eskisini kaldırman gerekebilir; bu da telefondaki listeleri siler. Uygulamayı dağıtmadan önce
> [imzalama adımlarını](https://flet.dev/docs/publish/android) tamamla.

## Öneriler nasıl hesaplanıyor?

Puanların, favorilerin ve okuma listen bir zevk profiline dönüşür; 1 ve 2 puan eksi yazar. Diğer
kitaplar ortak yazar, konu ve kategoriye göre sıralanır. Az kitapta geçen konular daha belirleyicidir.
Rastgelelik yoktur. Kod: [`src/kitap/oneri.py`](src/kitap/oneri.py)

## Veriler

Her şey cihazdaki bir SQLite dosyasında durur, sunucuya gönderilmez. Şifreler `scrypt` ile
tuzlanarak özetlenir. İnternet araması, yazdığın kelimeleri Google Books ve Open
Library'ye gönderir; katalogdaki kapaklar da aynı servislerden alınır. Cihazlar arası eşitleme yoktur.

## Klasörler

```
src/main.py      başlangıç
src/kitap/       veri, öneri, arama (arayüzden bağımsız)
src/arayuz/      ekranlar
tests/           testler
```

Yazı tipleri Literata ve Source Sans 3, SIL Open Font License ile dağıtılır.
