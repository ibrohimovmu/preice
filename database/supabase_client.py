import os
from supabase import create_client, Client
import config

SUPABASE_URL = os.getenv("SUPABASE_URL") or config.SUPABASE_URL
SUPABASE_KEY = os.getenv("SUPABASE_KEY") or config.SUPABASE_KEY

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
