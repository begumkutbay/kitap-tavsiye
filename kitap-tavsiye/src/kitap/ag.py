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
    import httpx

    AgHatasi = httpx.HTTPError

    def Istemci(): 
        return httpx.AsyncClient(timeout=12, follow_redirects=True)
