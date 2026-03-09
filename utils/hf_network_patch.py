import socket, aiohttp, httpx, requests, logging

logger = logging.getLogger(__name__)

# THE ULTIMATE GLOBAL INJECTION (v92-PREMIUM)
# Verified Global Routing Map
NET_MAP = {
    'api.telegram.org': '149.154.167.220',
    'yitxzokckddnqctufaei.supabase.co': '172.64.149.246',
    'api.groq.com': '104.18.42.236', # Updated Groq IP
    'huggingface.co': '65.9.46.108',
    'yoyomedia.in': '104.26.4.58',
    'text.pollinations.ai': '104.22.4.152', # ZAI Direct IP
    'api.g2bulk.com': '104.18.23.111', # SMS/Notify IP
}

def apply_patch():
    """Apply global monkeypatches to bypass DNS and networking restrictions."""
    print("🛡️ [NETWORK] Applying Global Resilience Patch (v92-ULTRA-FAST)...", flush=True)

    # Pre-parse hosts for fast lookup
    hosts = list(NET_MAP.keys())

    # 1. AIOHTTP (Telegram/Aiogram)
    _orig_aio_request = aiohttp.ClientSession._request
    def _patched_aio_request(self, method, str_or_url, **kwargs):
        url_str = str(str_or_url)
        for host in hosts:
            if host in url_str:
                url_str = url_str.replace(host, NET_MAP[host])
                kwargs.setdefault('headers', {})['Host'] = host
                kwargs['ssl'] = False 
                break
        return _orig_aio_request(self, method, url_str, **kwargs)
    aiohttp.ClientSession._request = _patched_aio_request

    # 2. HTTPX (Supabase/Groq)
    _orig_httpx_send = httpx.AsyncClient.send
    async def _patched_httpx_send(self, request, **kwargs):
        url_str = str(request.url)
        for host in hosts:
            if host in url_str:
                request.url = httpx.URL(url_str.replace(host, NET_MAP[host]))
                request.headers['Host'] = host
                break
        return await _orig_httpx_send(self, request, **kwargs)
    httpx.AsyncClient.send = _patched_httpx_send

    # 3. REQUESTS (SMM/Others)
    _orig_req_request = requests.Session.request
    def _patched_req_request(self, method, url, **kwargs):
        url_str = str(url)
        for host in hosts:
            if host in url_str:
                url_str = url_str.replace(host, NET_MAP[host])
                kwargs.setdefault('headers', {})['Host'] = host
                kwargs['verify'] = False 
                break
        return _orig_req_request(self, method, url_str, **kwargs)
    requests.Session.request = _patched_req_request

    # 4. SOCKET (Low-level)
    _orig_getaddrinfo = socket.getaddrinfo
    def _safe_getaddrinfo(h, p, f=0, t=0, pr=0, fl=0):
        if h in NET_MAP:
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (NET_MAP[h], p))]
        return _orig_getaddrinfo(h, p, f, t, pr, fl)
    socket.getaddrinfo = _safe_getaddrinfo

    print("✅ [NETWORK] Global Injection v92 Active.", flush=True)
