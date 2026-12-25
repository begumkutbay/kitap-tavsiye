"""Sunucusuz web sürümünde veritabanını tarayıcının kalıcı alanında tutar.

Tarayıcıdaki Python'un dosyaları sayfa kapanınca silinir. Bu yüzden veritabanı
açılışta tarayıcı deposundan yüklenir, her değişiklikten sonra oraya yazılır.
"""

import asyncio
import base64
import tempfile
from pathlib import Path

from .depo import Depo

ANAHTAR = "kitap-tavsiye.db"


async def ac(tercihler) -> Depo:
    yol = Path(tempfile.mkdtemp()) / "kitap.db"
    kayitli = await tercihler.get(ANAHTAR)
    if kayitli:
        yol.write_bytes(base64.b64decode(kayitli))
    return Depo(yol)


async def izle(depo: Depo, tercihler, aralik: float = 0.5):
    son = -1  # açılıştaki hâli de bir kez yaz
    while True:
        await asyncio.sleep(aralik)
        if depo.degisiklik != son:
            simdi = depo.degisiklik
            await tercihler.set(ANAHTAR, base64.b64encode(depo.yedek()).decode())
            son = simdi
