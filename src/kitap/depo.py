"""SQLite veri deposu: hesaplar, kitaplar ve kullanıcı kayıtları."""

import hashlib
import hmac
import json
import os
import sqlite3
import threading
import time
from datetime import date
from pathlib import Path

from .gunluk import Kayit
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
CREATE TABLE IF NOT EXISTS gunluk (
    kullanici_id INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    kitap_id INTEGER NOT NULL REFERENCES kitap(id) ON DELETE CASCADE,
    tarih TEXT NOT NULL,
    sayfa INTEGER NOT NULL,                    -- 0: kullanıcı kaydı sildi
    zaman REAL NOT NULL,
    PRIMARY KEY (kullanici_id, tarih, kitap_id)
);
CREATE TABLE IF NOT EXISTS silinen (
    kullanici_id INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    anahtar TEXT NOT NULL,
    zaman REAL NOT NULL,
    PRIMARY KEY (kullanici_id, anahtar)
);
CREATE TABLE IF NOT EXISTS ayar (anahtar TEXT PRIMARY KEY, deger TEXT);
"""


KITAP_ALANLARI = ("baslik", "yazar", "kategori", "yil", "sayfa", "aciklama", "etiketler",
                  "isbn", "dil", "yayinevi", "kapak")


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
        self.surum = 0  # kullanıcı verisi değiştikçe artar; eşitleme bunu izler
        self._db = sqlite3.connect(yol or varsayilan_yol(), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        with self._kilit, self._db:
            self._db.executescript(SEMA)
            self._sutun_ekle("durum", "ilerleme", "INTEGER NOT NULL DEFAULT 0")
            self._sutun_ekle("kullanici", "tema", "TEXT NOT NULL DEFAULT 'gece'")
            self._sutun_ekle("kullanici", "tema_zaman", "REAL NOT NULL DEFAULT 0")
            self._sutun_ekle("kullanici", "bulut_id", "TEXT")
            self._sutun_ekle("kullanici", "eposta", "TEXT NOT NULL DEFAULT ''")
            self._sutun_ekle("kullanici", "jeton", "TEXT NOT NULL DEFAULT ''")
            self._sutun_ekle("kullanici", "hedef", "INTEGER NOT NULL DEFAULT 0")
            self._sutun_ekle("kullanici", "hedef_zaman", "REAL NOT NULL DEFAULT 0")
            self._sutun_ekle("durum", "notlar", "TEXT NOT NULL DEFAULT ''")
            self._sutun_ekle("durum", "bitis", "TEXT")
            # Kullanıcının elindeki baskının sayfa sayısı; katalogda sayfa bilgisi yoktur.
            self._sutun_ekle("durum", "baski_sayfa", "INTEGER")
            self._sutun_ekle("durum", "ozetim", "TEXT NOT NULL DEFAULT ''")
            self._sutun_ekle("durum", "alintilar", "TEXT NOT NULL DEFAULT '[]'")
            self._sutun_ekle("durum", "zaman", "REAL NOT NULL DEFAULT 0")
            self._sutun_ekle("kitap", "zaman", "REAL NOT NULL DEFAULT 0")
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
                "SELECT id, ad, koyu_tema, tema, bulut_id, eposta, jeton, hedef FROM kullanici WHERE id = ?", (kullanici_id,)
            ).fetchone()

    def hedef_kaydet(self, kullanici_id: int, hedef: int):
        """Bir yılda okunmak istenen kitap sayısı; 0 hedef yok demektir."""
        with self._kilit, self._db:
            self._db.execute("UPDATE kullanici SET hedef = ?, hedef_zaman = ? WHERE id = ?",
                             (max(0, min(999, hedef)), time.time(), kullanici_id))
            self.surum += 1

    # --- bulut hesabı -----------------------------------------------------
    def bulut_hesabi(self, bulut_id: str, ad: str, eposta: str) -> int:
        """Bulut kullanıcısının bu cihazdaki kaydını bulur ya da açar."""
        with self._kilit, self._db:
            s = self._db.execute("SELECT id FROM kullanici WHERE bulut_id = ?", (bulut_id,)).fetchone()
            if s:
                self._db.execute("UPDATE kullanici SET ad = ?, eposta = ? WHERE id = ?", (ad, eposta, s["id"]))
                return s["id"]
            return self._db.execute(
                "INSERT INTO kullanici (ad, ad_sade, tuz, ozet, bulut_id, eposta) VALUES (?, ?, ?, ?, ?, ?)",
                (ad, f"bulut:{bulut_id}", b"", b"", bulut_id, eposta),
            ).lastrowid

    def jeton_kaydet(self, kullanici_id: int, jeton: str):
        with self._kilit, self._db:
            self._db.execute("UPDATE kullanici SET jeton = ? WHERE id = ?", (jeton, kullanici_id))

    def kullanici_sil(self, kullanici_id: int):
        """Kullanıcıyı ve listesini bu cihazdan kaldırır."""
        with self._kilit, self._db:
            self._db.execute("DELETE FROM kitap WHERE sahip = ? AND sahip != 0", (kullanici_id,))
            self._db.execute("DELETE FROM kullanici WHERE id = ?", (kullanici_id,))

    def disari(self, kullanici_id: int) -> dict:
        """Kullanıcının bütün listesi, JSON'a çevrilebilir biçimde. z: son değişiklik zamanı."""
        with self._kilit:
            u = self._db.execute("SELECT * FROM kullanici WHERE id = ?", (kullanici_id,)).fetchone()
            durum = self._db.execute(
                """SELECT k.kaynak || '/' || k.kaynak_id AS a, d.* FROM durum d
                   JOIN kitap k ON k.id = d.kitap_id WHERE d.kullanici_id = ?""", (kullanici_id,)).fetchall()
            gunluk = self._db.execute(
                """SELECT g.tarih || '|' || k.kaynak || '/' || k.kaynak_id AS a, g.sayfa, g.zaman FROM gunluk g
                   JOIN kitap k ON k.id = g.kitap_id WHERE g.kullanici_id = ?""", (kullanici_id,)).fetchall()
            kitap = self._db.execute(
                "SELECT * FROM kitap WHERE sahip = ? AND sahip != 0", (kullanici_id,)).fetchall()
            silinen = self._db.execute(
                "SELECT anahtar, zaman FROM silinen WHERE kullanici_id = ?", (kullanici_id,)).fetchall()
        return {
            "tema": {"ad": u["tema"], "koyu": bool(u["koyu_tema"]), "z": u["tema_zaman"]},
            "hedef": {"n": u["hedef"], "z": u["hedef_zaman"]},
            "durum": {s["a"]: {"favori": s["favori"], "okuma": s["okuma"], "puan": s["puan"],
                               "ilerleme": s["ilerleme"], "notlar": s["notlar"], "bitis": s["bitis"],
                               "ozetim": s["ozetim"], "alintilar": json.loads(s["alintilar"]),
                               "baski_sayfa": s["baski_sayfa"],
                               "z": s["zaman"]} for s in durum},
            "gunluk": {s["a"]: {"n": s["sayfa"], "z": s["zaman"]} for s in gunluk},
            "kitap": {f"{s['kaynak']}/{s['kaynak_id']}": {**{a: s[a] for a in KITAP_ALANLARI}, "z": s["zaman"]}
                      for s in kitap},
            "silinen": {s["anahtar"]: s["zaman"] for s in silinen},
        }

    def birlestir(self, kullanici_id: int, gelen: dict) -> bool:
        """Başka cihazdan gelen listeyi ekler; her kayıtta yeni olan kazanır. Değişti mi?"""
        once = self.disari(kullanici_id)
        with self._kilit, self._db:
            t = gelen.get("tema") or {}
            if t.get("z", 0) > once["tema"]["z"]:
                self._db.execute("UPDATE kullanici SET tema = ?, koyu_tema = ?, tema_zaman = ? WHERE id = ?",
                                 (t["ad"], t["koyu"], t["z"], kullanici_id))
            h = gelen.get("hedef") or {}
            if h.get("z", 0) > once["hedef"]["z"]:
                self._db.execute("UPDATE kullanici SET hedef = ?, hedef_zaman = ? WHERE id = ?",
                                 (h["n"], h["z"], kullanici_id))
            silinen = dict(once["silinen"])
            for a, z in (gelen.get("silinen") or {}).items():
                if z > silinen.get(a, -1):
                    silinen[a] = z
                    self._db.execute("INSERT OR REPLACE INTO silinen VALUES (?, ?, ?)", (kullanici_id, a, z))
                    kaynak, kaynak_id = a.split("/", 1)
                    self._db.execute(
                        """DELETE FROM kitap WHERE sahip = ? AND sahip != 0 AND kaynak = ? AND kaynak_id = ?
                           AND zaman <= ?""", (kullanici_id, kaynak, kaynak_id, z))
            for a, k in (gelen.get("kitap") or {}).items():
                if k["z"] <= silinen.get(a, -1):
                    continue
                kaynak, kaynak_id = a.split("/", 1)
                if a not in once["kitap"]:
                    alan = {x: k[x] for x in KITAP_ALANLARI}
                    alan["etiketler"] = [e for e in alan["etiketler"].split("|") if e]
                    self._kitap_yaz(Kitap(**alan, kaynak=kaynak, kaynak_id=kaynak_id, sahip=kullanici_id), k["z"])
                elif k["z"] > once["kitap"][a]["z"]:
                    self._db.execute(
                        f"""UPDATE kitap SET {", ".join(f"{x} = ?" for x in KITAP_ALANLARI)}, zaman = ?
                            WHERE sahip = ? AND kaynak = ? AND kaynak_id = ?""",
                        (*[k[x] for x in KITAP_ALANLARI], k["z"], kullanici_id, kaynak, kaynak_id))
            for a, d in (gelen.get("durum") or {}).items():
                eski = once["durum"].get(a)
                if eski and d["z"] <= eski["z"]:
                    continue
                # Eski sürümün yazdığı kayıtta olmayan alanlar bu cihazdaki değerini korur.
                d = {"notlar": "", "bitis": None, "ozetim": "", "alintilar": [], "baski_sayfa": None, **(eski or {}), **d}
                kaynak, kaynak_id = a.split("/", 1)
                self._db.execute(
                    """INSERT OR REPLACE INTO durum
                       (kullanici_id, kitap_id, favori, okuma, puan, ilerleme, notlar, bitis, ozetim, alintilar, baski_sayfa, zaman)
                       SELECT ?, id, ?, ?, ?, ?, ?, ?, ?, ?, ?, ? FROM kitap
                       WHERE kaynak = ? AND kaynak_id = ? AND sahip IN (0, ?)""",
                    (kullanici_id, d["favori"], d["okuma"], d["puan"], d["ilerleme"],
                     d["notlar"], d["bitis"], d["ozetim"], json.dumps(d["alintilar"], ensure_ascii=False),
                     d["baski_sayfa"], d["z"],
                     kaynak, kaynak_id, kullanici_id))
            for a, g in (gelen.get("gunluk") or {}).items():
                if g["z"] > once["gunluk"].get(a, {"z": -1})["z"]:
                    tarih, anahtar = a.split("|", 1)
                    self._db.execute(
                        """INSERT OR REPLACE INTO gunluk (kullanici_id, kitap_id, tarih, sayfa, zaman)
                           SELECT ?, id, ?, ?, ? FROM kitap
                           WHERE kaynak = ? AND kaynak_id = ? AND sahip IN (0, ?)""",
                        (kullanici_id, tarih, g["n"], g["z"], *anahtar.split("/", 1), kullanici_id))
        return self.disari(kullanici_id) != once

    def tema_kaydet(self, kullanici_id: int, tema: str, koyu: bool):
        with self._kilit, self._db:
            self._db.execute(
                "UPDATE kullanici SET tema = ?, koyu_tema = ?, tema_zaman = ? WHERE id = ?",
                (tema, koyu, time.time(), kullanici_id),
            )
            self.surum += 1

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
    def _kitap_yaz(self, k: Kitap, zaman: float = 0) -> int:
        kaynak_id = k.kaynak_id or f"{sadelestir(k.baslik)}|{sadelestir(k.yazar)}"
        self._db.execute(
            """INSERT OR IGNORE INTO kitap
               (sahip, kaynak, kaynak_id, baslik, yazar, kategori, yil, sayfa,
                aciklama, etiketler, isbn, dil, yayinevi, kapak, zaman)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (k.sahip, k.kaynak, kaynak_id, k.baslik, k.yazar, k.kategori, k.yil, k.sayfa,
             k.aciklama, "|".join(k.etiketler), k.isbn, k.dil, k.yayinevi, k.kapak,
             zaman),
        )
        return self._db.execute(
            "SELECT id FROM kitap WHERE sahip = ? AND kaynak = ? AND kaynak_id = ?",
            (k.sahip, k.kaynak, kaynak_id),
        ).fetchone()["id"]

    def kitaplar(self, kullanici_id: int) -> list[Kitap]:
        """Ortak katalog + kullanıcının kendi ekledikleri."""
        with self._kilit:
            satirlar = self._db.execute(
                """SELECT k.*, d.favori, d.okuma, d.puan, d.ilerleme, d.notlar, d.bitis,
                          d.ozetim, d.alintilar, d.baski_sayfa FROM kitap k
                   LEFT JOIN durum d ON d.kitap_id = k.id AND d.kullanici_id = ?
                   WHERE k.sahip IN (0, ?) ORDER BY k.id""",
                (kullanici_id, kullanici_id),
            ).fetchall()
        sonuc = []
        for s in satirlar:
            alan = dict(s)
            del alan["kapak_arandi"], alan["zaman"]
            alan["sayfa"] = alan.pop("baski_sayfa") or alan["sayfa"]
            alan["ilerleme"] = alan["ilerleme"] or 0
            alan["notlar"], alan["ozetim"] = alan["notlar"] or "", alan["ozetim"] or ""
            alan["alintilar"] = json.loads(alan["alintilar"] or "[]")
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
                self.surum += 1
                return self._kitap_yaz(k, time.time()), True

    def kitap_duzenle(self, kullanici_id: int, kitap_id: int, k: Kitap):
        """Yalnızca kullanıcının kendi eklediği kitabı değiştirir."""
        if not k.baslik.strip() or not k.yazar.strip():
            raise KayitHatasi("Kitap adı ve yazar boş bırakılamaz.")
        with self._kilit, self._db:
            self._db.execute(
                """UPDATE kitap SET baslik = ?, yazar = ?, kategori = ?, yil = ?, sayfa = ?, aciklama = ?,
                   etiketler = ?, zaman = ? WHERE id = ? AND sahip = ? AND sahip != 0""",
                (k.baslik.strip(), k.yazar.strip(), k.kategori, k.yil, k.sayfa, k.aciklama,
                 "|".join(k.etiketler), time.time(), kitap_id, kullanici_id))
            self.surum += 1

    def kitap_sil(self, kullanici_id: int, kitap_id: int):
        """Yalnızca kullanıcının kendi eklediği kitabı siler."""
        with self._kilit, self._db:
            s = self._db.execute(
                "SELECT kaynak, kaynak_id FROM kitap WHERE id = ? AND sahip = ? AND sahip != 0",
                (kitap_id, kullanici_id),
            ).fetchone()
            if s:
                self._db.execute("DELETE FROM kitap WHERE id = ?", (kitap_id,))
                self._db.execute(
                    "INSERT OR REPLACE INTO silinen VALUES (?, ?, ?)",
                    (kullanici_id, f"{s['kaynak']}/{s['kaynak_id']}", time.time()),
                )
                self.surum += 1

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
        assert alan in ("favori", "okuma", "puan", "ilerleme", "notlar", "bitis", "ozetim", "alintilar", "baski_sayfa")
        with self._kilit, self._db:
            self._db.execute(
                f"""INSERT INTO durum (kullanici_id, kitap_id, {alan}, zaman) VALUES (?, ?, ?, ?)
                    ON CONFLICT (kullanici_id, kitap_id)
                    DO UPDATE SET {alan} = excluded.{alan}, zaman = excluded.zaman""",
                (kullanici_id, kitap_id, deger, time.time()),
            )
            self.surum += 1

    def favori_yap(self, kullanici_id: int, kitap_id: int, favori: bool):
        self._durum_yaz(kullanici_id, kitap_id, "favori", int(favori))

    def okuma_yap(self, kullanici_id: int, kitap_id: int, okuma: str | None):
        if okuma is not None and okuma not in OKUMA_DURUMLARI:
            raise KayitHatasi("Geçersiz okuma durumu.")
        self._durum_yaz(kullanici_id, kitap_id, "okuma", okuma)
        self._durum_yaz(kullanici_id, kitap_id, "bitis", date.today().isoformat() if okuma == "okudum" else None)

    def not_yaz(self, kullanici_id: int, kitap_id: int, metin: str):
        self._durum_yaz(kullanici_id, kitap_id, "notlar", metin.strip()[:3000])

    def ozet_yaz(self, kullanici_id: int, kitap_id: int, metin: str):
        self._durum_yaz(kullanici_id, kitap_id, "ozetim", metin.strip()[:10000])

    def alintilari_yaz(self, kullanici_id: int, kitap_id: int, alintilar: list[dict]):
        temiz = [{"metin": a["metin"].strip()[:2000], "sayfa": a.get("sayfa")} for a in alintilar if a["metin"].strip()]
        self._durum_yaz(kullanici_id, kitap_id, "alintilar", json.dumps(temiz, ensure_ascii=False))

    def sayfa_sayisi_yaz(self, kullanici_id: int, kitap_id: int, sayfa: int | None):
        self._durum_yaz(kullanici_id, kitap_id, "baski_sayfa", sayfa or None)

    def bitis_yaz(self, kullanici_id: int, kitap_id: int, gun: date | None):
        self._durum_yaz(kullanici_id, kitap_id, "bitis", gun.isoformat() if gun else None)

    # --- okuma günlüğü -------------------------------------------------------
    def gunluk(self, kullanici_id: int) -> list[Kayit]:
        with self._kilit:
            return [Kayit(*s) for s in self._db.execute(
                "SELECT kitap_id, tarih, sayfa FROM gunluk WHERE kullanici_id = ? AND sayfa > 0 ORDER BY tarih",
                (kullanici_id,))]

    def gunluk_yaz(self, kullanici_id: int, kitap_id: int, gun: date, sayfa: int):
        """O gün okunan toplam sayfayı yazar; kitaptaki yeri de aradaki fark kadar ilerletir."""
        sayfa = max(0, min(5000, sayfa))
        with self._kilit:
            eski = next((k.sayfa for k in self.gunluk(kullanici_id)
                         if (k.kitap_id, k.tarih) == (kitap_id, gun.isoformat())), 0)
            if sayfa == eski:
                return
            with self._db:
                self._db.execute("INSERT OR REPLACE INTO gunluk VALUES (?, ?, ?, ?, ?)",
                                 (kullanici_id, kitap_id, gun.isoformat(), sayfa, time.time()))
                self.surum += 1
            k = self.kitap(kullanici_id, kitap_id)
            if k.sayfa:
                yuzde = k.ilerleme + (sayfa - eski) * 100 / k.sayfa
                self._durum_yaz(kullanici_id, kitap_id, "ilerleme", max(0, min(100, round(yuzde, 4))))

    def ilerleme_yaz(self, kullanici_id: int, kitap_id: int, yuzde: int):
        self._durum_yaz(kullanici_id, kitap_id, "ilerleme", max(0, min(100, int(yuzde))))

    def puan_ver(self, kullanici_id: int, kitap_id: int, puan: int | None):
        if puan is not None and puan not in range(1, 6):
            raise KayitHatasi("Puan 1 ile 5 arasında olmalı.")
        self._durum_yaz(kullanici_id, kitap_id, "puan", puan)
