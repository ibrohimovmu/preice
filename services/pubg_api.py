import aiohttp
from typing import Dict, Any, Optional

class PUBGAPI:
    """PUBG UC Top-up API via G2Bulk."""
    
    def __init__(self, api_key: str, base_url: str = "https://api.g2bulk.com/v1"):
        self.key = api_key
        self.base_url = base_url
        self._session = None

    async def _get_session(self):
        if self._session is None or self._session.closed:
            # G2Bulk uses X-API-Key header
            self._session = aiohttp.ClientSession(headers={"X-API-Key": self.key})
        return self._session

    async def get_products(self) -> Optional[list]:
        """Fetch available products from G2Bulk."""
        session = await self._get_session()
        try:
            async with session.get(f"{self.base_url}/products") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    # Return only PUBG related products if possible
                    return data
        except Exception as e:
            print(f"G2Bulk API Error (get_products): {e}")
        return None

    async def place_order(self, product_id: str, player_id: str) -> Optional[Dict[str, Any]]:
        """Place a recharge order on G2Bulk."""
        session = await self._get_session()
        payload = {
            "product_id": product_id,
            "player_id": player_id,
        }
        try:
            # G2Bulk order endpoint (predicted based on common patterns)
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
            print(f"PUBG API Error (check_status): {e}")
        return None

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
            print("PUBG: Session closed", flush=True)
