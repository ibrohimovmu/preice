# FILMFLOW CONFIG (v90-ULTIMATE)
import os
from dotenv import load_dotenv

load_dotenv()

# Standard Hostnames - Multi-layer Patching in app.py handles DNS issues
# API Keys - TO BE SET VIA ENVIRONMENT VARIABLES
FILMFLOW_TOKEN = os.getenv("FILMFLOW_TOKEN")
EDTECH_TOKEN = os.getenv("EDTECH_TOKEN")
TOKEN = EDTECH_TOKEN

ADMIN_ID = int(os.getenv("ADMIN_ID", "7021334895"))
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "7021334895").split(",")]

# API Keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
ALT_AI_KEY = os.getenv("ALT_AI_KEY")
SEC_AI_KEY = os.getenv("SEC_AI_KEY")

# AI Config
ZAI_API_KEY = os.getenv("ZAI_API_KEY")
ZAI_BASE_URL = os.getenv("ZAI_BASE_URL", "https://text.pollinations.ai/openai")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")

# API Keys
SMS_API_KEY = os.getenv("SMS_API_KEY")
G2BULK_API_KEY = os.getenv("G2BULK_API_KEY")

# SUPABASE - TO BE SET VIA ENVIRONMENT VARIABLES
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# SMM
SMM_URL = os.getenv("SMM_URL", "https://yoyomedia.in/api/v2")
SMM_API_KEY = os.getenv("SMM_API_KEY")

# App Settings
REQUIRED_CHANNEL = os.getenv("REQUIRED_CHANNEL", "@filmflowuz")
USD_RATE = int(os.getenv("USD_RATE", "13000"))
MARKUP = float(os.getenv("MARKUP", "1.3"))
BOT_CREATION_PRICE = int(os.getenv("BOT_CREATION_PRICE", "50000"))

# Updated for deploy: 2026-03-08 11:35 (Compliance)
HF_TOKEN = os.getenv("HF_TOKEN", "")


TG_PROXY_URL = os.getenv("TG_PROXY_URL", "https://api.telegram.org") # Using Hardcoded DNS Bypass

# Branding
MAIN_BOT_USERNAME = os.getenv("MAIN_BOT_USERNAME", "FlowSafeGarant_bot")
FILM_FLOW_BOT = os.getenv("FILM_FLOW_BOT", "filmflowuzbot")
FILM_FLOW_CHANNEL = os.getenv("FILM_FLOW_CHANNEL", "filmflowuz")
OFFICIAL_CHANNEL = os.getenv("OFFICIAL_CHANNEL", "ibrohmwv")
SITE_URL = os.getenv("SITE_URL", "https://flowfilmuz.xyz")

# Crypto Payment
CRYPTO_PAY_TOKEN = os.getenv("CRYPTO_PAY_TOKEN", "536527:AAMxKp7goGzx7bQvHaQlDbwonW3ceOxIJGW")