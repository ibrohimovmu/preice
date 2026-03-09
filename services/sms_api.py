import aiohttp
from typing import Dict, Any, Optional

class SMSManAPI:
    """SMS-MAN API client for virtual number purchases."""
    
    def __init__(self, api_key: str):
        self.token = api_key
        self.base = "https://api.sms-man.com/control"
        self._session = None

    async def get_session(self):
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    async def _request(self, endpoint: str, params: dict = None) -> Optional[Dict[str, Any]]:
        """Base GET request to SMS-MAN API."""
        if params is None:
            params = {}
        params["token"] = self.token
        
        session = await self.get_session()
        try:
            async with session.get(
                f"{self.base}/{endpoint}",
                params=params
            ) as resp:
                text = await resp.text()
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    if isinstance(data, dict) and "error_code" in data:
                        print(f"SMS-MAN error: {data.get('error_msg', data)}")
                        return None
                    return data
                else:
                    print(f"SMS-MAN HTTP {resp.status}: {text[:200]}")
                    return None
        except Exception as e:
            print(f"SMS-MAN API Error: {e}")
            return None

    async def get_balance(self) -> Optional[float]:
        """Get account balance in USD."""
        data = await self._request("get-balance")
        if data and "balance" in data:
            return float(data["balance"])
        return None

    async def get_prices(self, country_id: int, app_id: int = 3) -> Optional[Dict]:
        """Get price for a country + application (default: Telegram=3)."""
        data = await self._request("get-prices", {
            "country_id": country_id,
            "application_id": app_id
        })
        return data

    async def get_limits(self, country_id: int, app_id: int = 3) -> Optional[Dict]:
        """Get available number count for a country + application."""
        data = await self._request("limits", {
            "country_id": country_id,
            "application_id": app_id
        })
        return data

    async def buy_number(self, country_id: int, app_id: int = 3) -> Optional[Dict[str, Any]]:
        """Buy a virtual number. Returns {request_id, country_id, application_id, number, ...}"""
        data = await self._request("get-number", {
            "country_id": country_id,
            "application_id": app_id
        })
        return data

    async def get_sms(self, request_id: int) -> Optional[Dict[str, Any]]:
        """Check SMS status for a request. Returns {request_id, sms_code, ...}"""
        data = await self._request("get-sms", {
            "request_id": request_id
        })
        return data

    async def set_status(self, request_id: int, status: str) -> Optional[Dict]:
        """Set request status. status can be: reject, used"""
        data = await self._request("set-status", {
            "request_id": request_id,
            "status": status
        })
        return data
