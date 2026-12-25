"""Google Books ve Open Library araması ile mağaza bağlantıları.

İki servis de anahtarsız kullanılır; depoda gizli bilgi bulunmaz.
"""

import asyncio
from urllib.parse import quote, quote_plus

import httpx

from .metin import sadelestir
from .model import Kitap

GOOGLE = "https://www.googleapis.com/books/v1/volumes"
OPEN_LIBRARY = "https://openlibrary.org/search.json"
KATEGORI_ESLEME = {
    "science fiction": "Bilim Kurgu", "bilim kurgu": "Bilim Kurgu", "fantasy": "Fantastik",
    "detective": "Polisiye", "mystery": "Polisiye", "crime": "Polisiye", "polisiye": "Polisiye",
    "biography": "Biyografi", "history": "Tarih", "tarih": "Tarih",
    "self-help": "Kişisel Gelişim", "psychology": "Kişisel Gelişim",
    "juvenile": "Çocuk", "children": "Çocuk", "philosophy": "Felsefe",
    "fiction": "Roman", "roman": "Roman",
}


class AramaHatasi(RuntimeError):
    """İki servise de ulaşılamadığında yükseltilir."""


def _kategori(adlar: list[str]) -> str:
    metin = " ".join(adlar).lower()
    return next((tr for anahtar, tr in KATEGORI_ESLEME.items() if anahtar in metin), "Genel")


def _googledan(oge: dict) -> Kitap | None:
    v = oge.get("volumeInfo", {})
    if not v.get("title"):
        return None
    yil = str(v.get("publishedDate", ""))[:4]
    isbnler = {i.get("type"): i.get("identifier", "") for i in v.get("industryIdentifiers", [])}
    return Kitap(
        baslik=v["title"],
        yazar=", ".join(v.get("authors", [])[:3]) or "Yazar bilinmiyor",
        kategori=_kategori(v.get("categories", [])),
        yil=int(yil) if yil.isdigit() else None,
        sayfa=v.get("pageCount") or None,
        aciklama=v.get("description", ""),
        isbn=isbnler.get("ISBN_13") or isbnler.get("ISBN_10", ""),
        dil=v.get("language", "").upper(),
        yayinevi=v.get("publisher", ""),
        kapak=v.get("imageLinks", {}).get("thumbnail", "").replace("http://", "https://"),
        kaynak="google",
        kaynak_id=oge.get("id", ""),
    )


def _open_librarydan(d: dict) -> Kitap | None:
    if not d.get("title"):
        return None
    kapak = d.get("cover_i")
    return Kitap(
        baslik=d["title"],
        yazar=", ".join(d.get("author_name", [])[:3]) or "Yazar bilinmiyor",
        kategori=_kategori(d.get("subject", [])[:15]),
        yil=d.get("first_publish_year"),
        sayfa=d.get("number_of_pages_median") or None,
        kapak=f"https://covers.openlibrary.org/b/id/{kapak}-M.jpg" if kapak else "",
        kaynak="openlibrary",
        kaynak_id=d.get("key", ""),
    )


async def ara(sorgu: str, adet: int = 20, istemci: httpx.AsyncClient | None = None) -> list[Kitap]:
    """İki servisi birlikte arar, tekrarları eler. Biri çökerse diğeri yeter."""
    kendi = istemci is None
    istemci = istemci or httpx.AsyncClient(timeout=12, follow_redirects=True)

    async def getir(url: str, params: dict) -> dict:
        yanit = await istemci.get(url, params=params)
        yanit.raise_for_status()
        return yanit.json()

    try:
        google, acik = await asyncio.gather(
            getir(GOOGLE, {"q": sorgu, "maxResults": adet, "langRestrict": "tr"}),
            getir(OPEN_LIBRARY, {
                "q": sorgu, "limit": adet,
                "fields": "key,title,author_name,first_publish_year,"
                          "number_of_pages_median,cover_i,subject",
            }),
            return_exceptions=True,
        )
    finally:
        if kendi:
            await istemci.aclose()

    if isinstance(google, Exception) and isinstance(acik, Exception):
        raise AramaHatasi("Kitap servislerine ulaşılamadı. İnternet bağlantını kontrol et.")

    adaylar: list[Kitap | None] = []
    if not isinstance(google, BaseException):
        adaylar += [_googledan(o) for o in google.get("items", [])]
    if not isinstance(acik, BaseException):
        adaylar += [_open_librarydan(d) for d in acik.get("docs", [])]

    gorulen, sonuc = set(), []
    for k in filter(None, adaylar):
        imza = (sadelestir(k.baslik), sadelestir(k.yazar))
        if imza not in gorulen:
            gorulen.add(imza)
            sonuc.append(k)
    return sonuc[:adet]


async def kapak_bul(k: Kitap, istemci: httpx.AsyncClient) -> str:
    """Kitabın kapak adresi; güvenilir eşleşme yoksa boş metin.

    Yanlış kapak göstermemek için ad ve yazar soyadı birebir tutmalıdır.
    Servise ulaşılamazsa httpx.HTTPError yükselir, sonra yeniden denenebilir.
    """
    ad, soyad = sadelestir(k.baslik), sadelestir(k.yazar).split()[-1]
    soyad = soyad[:4]  # Dostoyevski / Dostoevsky gibi yazım farkları

    def uyar(aday: Kitap | None) -> bool:
        return bool(aday and aday.kapak and sadelestir(aday.baslik) == ad
                    and any(p.startswith(soyad) for p in sadelestir(aday.yazar).split()))

    acik = await istemci.get(OPEN_LIBRARY, params={
        "q": f"{k.baslik} {k.yazar}", "limit": 5, "fields": "key,title,author_name,cover_i"})
    acik.raise_for_status()
    for aday in map(_open_librarydan, acik.json().get("docs", [])):
        if uyar(aday):
            return aday.kapak
    google = await istemci.get(GOOGLE, params={
        "q": f'intitle:"{k.baslik}" inauthor:{k.yazar.split()[-1]}', "maxResults": 5})
    google.raise_for_status()
    return next((a.kapak for a in map(_googledan, google.json().get("items", [])) if uyar(a)), "")


def magaza_baglantilari(k: Kitap) -> list[tuple[str, str]]:
    """Fiyat göstermez; mağazanın kendi arama sayfasını açar."""
    q, qp = quote(k.baslik), quote_plus(f"{k.baslik} {k.yazar}")
    return [
        ("Kitapyurdu", "https://www.kitapyurdu.com/index.php?route=product/search&filter_name=" + q),
        ("D&R", "https://www.dr.com.tr/search?q=" + q),
        ("İdefix", "https://www.idefix.com/search?q=" + q),
        ("BKM Kitap", "https://www.bkmkitap.com/arama?q=" + q),
        ("Pandora", "https://www.pandora.com.tr/arama?q=" + q),
        ("Amazon", "https://www.amazon.com.tr/s?k=" + qp),
    ]
