import aiohttp
import os
import logging

logger = logging.getLogger(__name__)

API_KEY = os.getenv("SMM_API_KEY")
API_URL = os.getenv("SMM_URL", "https://yoyomedia.in/api/v2")

async def smm_api_call(action, data=None):
    if data is None: data = {}
    data['key'] = API_KEY
    data['action'] = action
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(API_URL, data=data) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    logger.error(f"SMM API Error: {resp.status}")
                    return None
    except Exception as e:
        logger.error(f"SMM API Exception: {e}")
        return None

async def get_smm_services():
    return await smm_api_call('services')

async def place_smm_order(service_id, link, quantity):
    return await smm_api_call('add', {
        'service': service_id,
        'link': link,
        'quantity': quantity
    })

async def get_smm_order_status(order_id):
    return await smm_api_call('status', {'order': order_id})
