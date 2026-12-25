"""İnternet istekleri: masaüstü ve telefonda httpx, tarayıcıda onun kendi fetch'i."""

import sys

if sys.platform == "emscripten":
    import json
    from urllib.parse import urlencode

    from pyodide.http import pyfetch

    class AgHatasi(Exception):
        pass

    class _Yanit:
        def __init__(self, durum: int, metin: str):
            self.durum, self.metin = durum, metin

        def raise_for_status(self):
            if self.durum >= 400:
                raise AgHatasi(f"HTTP {self.durum}")

        def json(self):
            return json.loads(self.metin)

    async def istek(yontem: str, url: str, govde=None, basliklar=None):
        """(durum kodu, JSON ya da None) döndürür."""
        try:
            secenek = {} if govde is None else {"body": json.dumps(govde)}
            y = await pyfetch(url, method=yontem, headers=basliklar or {}, **secenek)
            return y.status, _coz(await y.text())
        except Exception as h:
            raise AgHatasi(str(h)) from h

    class Istemci:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            await self.aclose()

        async def aclose(self):
            pass

        async def get(self, url: str, params: dict):
            try:
                y = await pyfetch(f"{url}?{urlencode(params)}")
                return _Yanit(y.status, await y.text())
            except Exception as h:  # fetch her ağ sorununu genel bir hatayla bildirir
                raise AgHatasi(str(h)) from h
else:
    import json

    import httpx

    AgHatasi = httpx.HTTPError

    async def istek(yontem: str, url: str, govde=None, basliklar=None):
        """(durum kodu, JSON ya da None) döndürür."""
        async with Istemci() as c:
            y = await c.request(yontem, url, json=govde, headers=basliklar)
            return y.status_code, _coz(y.text)

    def Istemci():
        return httpx.AsyncClient(timeout=12, follow_redirects=True)


def _coz(metin: str):
    try:
        return json.loads(metin) if metin else None
    except ValueError:
        return None
