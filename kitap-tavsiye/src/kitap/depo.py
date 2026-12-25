"""SQLite veri deposu: hesaplar, kitaplar ve kullanıcı kayıtları."""

import hashlib
import hmac
import os
import sqlite3
import threading
from pathlib import Path

from .katalog import KATALOG
from .metin import sadelestir
from .model import OKUMA_DURUMLARI, Kitap

SEMA = """
CREATE TABLE IF NOT EXISTS kullanici (
    id INTEGER PRIMARY KEY,
    ad TEXT NOT NULL,
    ad_sade TEXT NOT NULL UNIQUE,
    tuz BLOB NOT NULL,
    ozet BLOB NOT NULL,
    koyu_tema INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS kitap (
    id INTEGER PRIMARY KEY,
    sahip INTEGER NOT NULL DEFAULT 0,          -- 0: ortak katalog
    kaynak TEXT NOT NULL,
    kaynak_id TEXT NOT NULL,
    baslik TEXT NOT NULL,
    yazar TEXT NOT NULL,
    kategori TEXT NOT NULL,
    yil INTEGER,
    sayfa INTEGER,
    aciklama TEXT NOT NULL,
    etiketler TEXT NOT NULL,
    isbn TEXT NOT NULL,
    dil TEXT NOT NULL,
    yayinevi TEXT NOT NULL,
    kapak TEXT NOT NULL,
    UNIQUE (sahip, kaynak, kaynak_id)
);
CREATE TABLE IF NOT EXISTS durum (
    kullanici_id INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    kitap_id INTEGER NOT NULL REFERENCES kitap(id) ON DELETE CASCADE,
    favori INTEGER NOT NULL DEFAULT 0,
    okuma TEXT,
    puan INTEGER CHECK (puan BETWEEN 1 AND 5),
    PRIMARY KEY (kullanici_id, kitap_id)
);
CREATE TABLE IF NOT EXISTS ayar (anahtar TEXT PRIMARY KEY, deger TEXT);
"""


class KayitHatasi(ValueError):
    """Kullanıcıya olduğu gibi gösterilebilecek bir doğrulama hatası."""


def _ozetle(sifre: str, tuz: bytes) -> bytes:
    return hashlib.scrypt(sifre.encode(), salt=tuz, n=2**14, r=8, p=1, dklen=32)


def varsayilan_yol() -> Path:
    # Flet, paketlenmiş uygulamalarda (APK dahil) kalıcı klasörü bu değişkenle verir.
    klasor = os.getenv("FLET_APP_STORAGE_DATA")
    kok = Path(klasor) if klasor else Path.home() / ".kitap-tavsiye"
    kok.mkdir(parents=True, exist_ok=True)
    return kok / "kitap.db"


class Depo:
    def __init__(self, yol: str | Path | None = None):
        self._kilit = threading.RLock()
        self._db = sqlite3.connect(yol or varsayilan_yol(), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        with self._kilit, self._db:
            self._db.executescript(SEMA)
            self._sutun_ekle("durum", "ilerleme", "INTEGER NOT NULL DEFAULT 0")
            self._sutun_ekle("kullanici", "tema", "TEXT NOT NULL DEFAULT 'gece'")
            self._sutun_ekle("kitap", "kapak_arandi", "INTEGER NOT NULL DEFAULT 0")
            for k in KATALOG:
                self._kitap_yaz(k)

    def _sutun_ekle(self, tablo: str, sutun: str, tanim: str):
        """Eski sürümle oluşmuş veritabanını kayıpsız günceller."""
        if sutun not in [s["name"] for s in self._db.execute(f"PRAGMA table_info({tablo})")]:
            self._db.execute(f"ALTER TABLE {tablo} ADD COLUMN {sutun} {tanim}")

    @property
    def degisiklik(self) -> int:
        return self._db.total_changes

    def yedek(self) -> bytes:
        with self._kilit:
            return self._db.serialize()

    def kapat(self):
        self._db.close()

    # --- hesaplar ---------------------------------------------------------
    def kayit_ol(self, ad: str, sifre: str) -> int:
        ad = ad.strip()
        if len(ad) < 3:
            raise KayitHatasi("Kullanıcı adı en az 3 karakter olmalı.")
        if len(sifre) < 6:
            raise KayitHatasi("Şifre en az 6 karakter olmalı.")
        tuz = os.urandom(16)
        try:
            with self._kilit, self._db:
                return self._db.execute(
                    "INSERT INTO kullanici (ad, ad_sade, tuz, ozet) VALUES (?, ?, ?, ?)",
                    (ad, sadelestir(ad), tuz, _ozetle(sifre, tuz)),
                ).lastrowid
        except sqlite3.IntegrityError:
            raise KayitHatasi("Bu kullanıcı adı alınmış, başka bir ad dene.") from None

    def sifresiz_ac(self, ad: str) -> int:
        """Tek kişilik web sürümü için: yalnızca adla hesap açar, şifreyle girilemez."""
        ad = ad.strip()
        if not ad:
            raise KayitHatasi("Bir ad yaz.")
        with self._kilit, self._db:
            return self._db.execute(
                "INSERT INTO kullanici (ad, ad_sade, tuz, ozet) VALUES (?, ?, ?, ?)",
                (ad, sadelestir(ad), b"", b""),
            ).lastrowid

    def giris_yap(self, ad: str, sifre: str) -> int:
        with self._kilit:
            s = self._db.execute(
                "SELECT id, tuz, ozet FROM kullanici WHERE ad_sade = ?", (sadelestir(ad),)
            ).fetchone()
        tuz = s["tuz"] if s else b"\0" * 16
        ozet = _ozetle(sifre, tuz)
        if not s or not s["ozet"] or not hmac.compare_digest(ozet, s["ozet"]):
            raise KayitHatasi("Kullanıcı adı veya şifre yanlış.")
        return s["id"]

    def kullanici(self, kullanici_id: int) -> sqlite3.Row | None:
        with self._kilit:
            return self._db.execute(
                "SELECT id, ad, koyu_tema, tema FROM kullanici WHERE id = ?", (kullanici_id,)
            ).fetchone()

    def tema_kaydet(self, kullanici_id: int, tema: str, koyu: bool):
        with self._kilit, self._db:
            self._db.execute(
                "UPDATE kullanici SET tema = ?, koyu_tema = ? WHERE id = ?", (tema, koyu, kullanici_id)
            )

    # --- cihazda açık kalan oturum ------------------------------------------
    def oturum(self) -> int | None:
        with self._kilit:
            s = self._db.execute("SELECT deger FROM ayar WHERE anahtar = 'oturum'").fetchone()
        return int(s["deger"]) if s and s["deger"] else None

    def oturum_kaydet(self, kullanici_id: int | None):
        with self._kilit, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO ayar VALUES ('oturum', ?)",
                (str(kullanici_id) if kullanici_id else None,),
            )

    # --- kitaplar -----------------------------------------------------------
    def _kitap_yaz(self, k: Kitap) -> int:
        kaynak_id = k.kaynak_id or f"{sadelestir(k.baslik)}|{sadelestir(k.yazar)}"
        self._db.execute(
            """INSERT OR IGNORE INTO kitap
               (sahip, kaynak, kaynak_id, baslik, yazar, kategori, yil, sayfa,
                aciklama, etiketler, isbn, dil, yayinevi, kapak)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (k.sahip, k.kaynak, kaynak_id, k.baslik, k.yazar, k.kategori, k.yil, k.sayfa,
             k.aciklama, "|".join(k.etiketler), k.isbn, k.dil, k.yayinevi, k.kapak),
        )
        return self._db.execute(
            "SELECT id FROM kitap WHERE sahip = ? AND kaynak = ? AND kaynak_id = ?",
            (k.sahip, k.kaynak, kaynak_id),
        ).fetchone()["id"]

    def kitaplar(self, kullanici_id: int) -> list[Kitap]:
        """Ortak katalog + kullanıcının kendi ekledikleri."""
        with self._kilit:
            satirlar = self._db.execute(
                """SELECT k.*, d.favori, d.okuma, d.puan, d.ilerleme FROM kitap k
                   LEFT JOIN durum d ON d.kitap_id = k.id AND d.kullanici_id = ?
                   WHERE k.sahip IN (0, ?) ORDER BY k.id""",
                (kullanici_id, kullanici_id),
            ).fetchall()
        sonuc = []
        for s in satirlar:
            alan = dict(s)
            del alan["kapak_arandi"]
            alan["ilerleme"] = alan["ilerleme"] or 0
            alan["etiketler"] = [e for e in alan["etiketler"].split("|") if e]
            alan["favori"] = bool(alan["favori"])
            sonuc.append(Kitap(**alan))
        return sonuc

    def kitap(self, kullanici_id: int, kitap_id: int) -> Kitap | None:
        return next((k for k in self.kitaplar(kullanici_id) if k.id == kitap_id), None)

    def kitap_ekle(self, kullanici_id: int, k: Kitap) -> tuple[int, bool]:
        """Kitabı ekler. (id, yeni_mi) döndürür; aynı kitap varsa onu verir."""
        k.baslik, k.yazar = k.baslik.strip(), k.yazar.strip()
        if not k.baslik or not k.yazar:
            raise KayitHatasi("Kitap adı ve yazar boş bırakılamaz.")
        imza = (sadelestir(k.baslik), sadelestir(k.yazar))
        with self._kilit:
            for m in self.kitaplar(kullanici_id):
                if (sadelestir(m.baslik), sadelestir(m.yazar)) == imza:
                    return m.id, False
            k.sahip = kullanici_id
            with self._db:
                return self._kitap_yaz(k), True

    def kitap_sil(self, kullanici_id: int, kitap_id: int):
        """Yalnızca kullanıcının kendi eklediği kitabı siler."""
        with self._kilit, self._db:
            self._db.execute(
                "DELETE FROM kitap WHERE id = ? AND sahip = ? AND sahip != 0",
                (kitap_id, kullanici_id),
            )

    def kapaksizlar(self) -> list[Kitap]:
        """Kapağı daha önce aranmamış katalog kitapları."""
        with self._kilit:
            kimlikler = {s["id"] for s in self._db.execute(
                "SELECT id FROM kitap WHERE sahip = 0 AND kapak = '' AND kapak_arandi = 0")}
        return [k for k in self.kitaplar(0) if k.id in kimlikler]

    def kapak_kaydet(self, kitap_id: int, url: str):
        with self._kilit, self._db:
            self._db.execute("UPDATE kitap SET kapak = ?, kapak_arandi = 1 WHERE id = ?", (url, kitap_id))

    # --- favori, okuma listesi, puan -----------------------------------------
    def _durum_yaz(self, kullanici_id: int, kitap_id: int, alan: str, deger):
        assert alan in ("favori", "okuma", "puan", "ilerleme")
        with self._kilit, self._db:
            self._db.execute(
                f"""INSERT INTO durum (kullanici_id, kitap_id, {alan}) VALUES (?, ?, ?)
                    ON CONFLICT (kullanici_id, kitap_id) DO UPDATE SET {alan} = excluded.{alan}""",
                (kullanici_id, kitap_id, deger),
            )

    def favori_yap(self, kullanici_id: int, kitap_id: int, favori: bool):
        self._durum_yaz(kullanici_id, kitap_id, "favori", int(favori))

    def okuma_yap(self, kullanici_id: int, kitap_id: int, okuma: str | None):
        if okuma is not None and okuma not in OKUMA_DURUMLARI:
            raise KayitHatasi("Geçersiz okuma durumu.")
        self._durum_yaz(kullanici_id, kitap_id, "okuma", okuma)

    def ilerleme_yaz(self, kullanici_id: int, kitap_id: int, yuzde: int):
        self._durum_yaz(kullanici_id, kitap_id, "ilerleme", max(0, min(100, int(yuzde))))

    def puan_ver(self, kullanici_id: int, kitap_id: int, puan: int | None):
        if puan is not None and puan not in range(1, 6):
            raise KayitHatasi("Puan 1 ile 5 arasında olmalı.")
        self._durum_yaz(kullanici_id, kitap_id, "puan", puan)
