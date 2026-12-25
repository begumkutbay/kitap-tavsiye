"""Türkçe metinleri arama ve karşılaştırma için sadeleştirir."""

import unicodedata


def sadelestir(metin: str) -> str:
    """'Şeker PORTAKALI' -> 'seker portakali'."""
    metin = metin.replace("İ", "i").replace("I", "i").replace("ı", "i")
    ayrik = unicodedata.normalize("NFKD", metin.casefold())
    return " ".join("".join(h for h in ayrik if not unicodedata.combining(h)).split())
