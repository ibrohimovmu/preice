import aiohttp
from typing import Dict, Any, Optional

class G2BulkAPI:
    """General Game Top-up API via G2Bulk."""
    
    def __init__(self, api_key: str, base_url: str = "https://api.g2bulk.com/v1"):
        self.key = api_key
        self.base_url = base_url
        self._session = None

    async def _get_session(self):
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(headers={"X-API-Key": self.key})
        return self._session

    async def get_products(self, category_id: str = None) -> Optional[list]:
        """Fetch available products. Optionally filter by category."""
        session = await self._get_session()
        params = {}
        if category_id:
            params["category"] = category_id
            
        try:
            async with session.get(f"{self.base_url}/products", params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if isinstance(data, dict) and data.get("success"):
                        return data.get("products", [])
                    return data
        except Exception as e:
            print(f"G2Bulk API Error (get_products): {e}")
        return None

    async def place_order(self, product_id: str, player_id: str, zone_id: str = None) -> Optional[Dict[str, Any]]:
        """Place a recharge order. Some games (MLBB) require zone_id."""
        session = await self._get_session()
        payload = {
            "product_id": product_id,
            "player_id": player_id,
        }
        if zone_id:
            payload["zone_id"] = zone_id

        try:
            async with session.post(f"{self.base_url}/order/create", json=payload) as resp:
                return await resp.json()
        except Exception as e:
            print(f"G2Bulk API Error (place_order): {e}")
        return None

    async def check_status(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Check order status."""
        session = await self._get_session()
        try:
            async with session.get(f"{self.base_url}/order/{order_id}") as resp:
                return await resp.json()
        except Exception as e:
            print(f"G2Bulk API Error (check_status): {e}")
        return None

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
            print("G2Bulk: Session closed", flush=True)
