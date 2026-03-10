import aiohttp
import socket
from aiohttp import TCPConnector, FormData
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

class SMMPanelAPI:
    _session: Optional[aiohttp.ClientSession] = None
    _cache: Dict[str, Any] = {"services": [], "expiry": datetime.min}

    def __init__(self, api_url: str, api_key: str):
        self.url = api_url
        self.key = api_key
        key_display = (api_key[:8] + "...") if api_key else "None"
        print(f"SMM API Init: url={api_url}, key={key_display}", flush=True)

    @classmethod
    async def get_session(cls) -> aiohttp.ClientSession:
        if cls._session is None or cls._session.closed:
            connector = TCPConnector(
                family=socket.AF_INET,
                use_dns_cache=True,
                ttl_dns_cache=600,
                limit=10,
                force_close=False
            )
            timeout = aiohttp.ClientTimeout(total=30, connect=15, sock_read=25)
            cls._session = aiohttp.ClientSession(connector=connector, timeout=timeout)
            print("SMM: New session created", flush=True)
        return cls._session

    async def _request(self, action: str, **kwargs) -> Optional[Any]:
        payload = {"key": self.key, "action": action, **kwargs}
        session = await self.get_session()
        try:
            async with session.post(self.url, data=payload) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    body = await resp.text()
                    print(f"SMM API HTTP {resp.status}: {body[:200]}", flush=True)
        except Exception as e:
            print(f"SMM API Error: {type(e).__name__}: {e}", flush=True)
        return None

    async def get_services(self, force_refresh: bool = False) -> list:
        if not force_refresh and datetime.now() < self._cache["expiry"]:
            if self._cache["services"]:
                return self._cache["services"]

        res = await self._request("services")
        if isinstance(res, list) and len(res) > 0:
            self._cache["services"] = res
            self._cache["expiry"] = datetime.now() + timedelta(minutes=30)
            print(f"SMM: Cached {len(res)} services", flush=True)
            return res
        # Return old cache if available
        if self._cache["services"]:
            print("SMM: Using old cache", flush=True)
            return self._cache["services"]
        return []

    async def place_order(self, service_id: int, link: str, quantity: int) -> Optional[Dict[str, Any]]:
        return await self._request("add", service=service_id, link=link, quantity=quantity)

    async def get_status(self, order_id: str) -> Optional[Dict[str, Any]]:
        return await self._request("status", order=order_id)

    @classmethod
    async def close(cls):
        if cls._session and not cls._session.closed:
            await cls._session.close()
            print("SMM: Session closed", flush=True)
