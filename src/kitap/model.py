from dataclasses import dataclass, field

OKUMA_DURUMLARI = {
    "okuyacagim": "Okuyacağım",
    "okuyorum": "Okuyorum",
    "okudum": "Okudum",
}


@dataclass
class Kitap:
    """Bir kitap ve (varsa) oturumdaki kullanıcının ona dair kayıtları.

    Bilinmeyen alanlar None ya da boş kalır; hiçbir değer uydurulmaz.
    """

    baslik: str
    yazar: str
    kategori: str = "Genel"
    yil: int | None = None
    sayfa: int | None = None
    aciklama: str = ""
    etiketler: list[str] = field(default_factory=list)
    isbn: str = ""
    dil: str = ""
    yayinevi: str = ""
    kapak: str = ""
    kaynak: str = "kullanici"
    kaynak_id: str = ""
    id: int | None = None
    sahip: int = 0
    favori: bool = False
    okuma: str | None = None
    puan: int | None = None
    ilerleme: float = 0  # okuma yüzdesi
    notlar: str = ""
    bitis: str | None = None  # "okudum" denen gün, YYYY-AA-GG
    ozetim: str = ""
    alintilar: list[dict] = field(default_factory=list)  # {"metin": str, "sayfa": int | None}

    @property
    def okunan_sayfa(self) -> int:
        return round((self.sayfa or 0) * self.ilerleme / 100)
