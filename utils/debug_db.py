import asyncio
import os
from supabase import create_async_client

URL = os.getenv("SUPABASE_URL")
KEY = os.getenv("SUPABASE_KEY")

async def debug_db():
    print("Connecting to Supabase...")
    client = await create_async_client(URL, KEY)
    try:
        # Try to fetch one user to see columns
        res = await client.table("platform_users").select("*").limit(1).execute()
        print("Columns in platform_users:", res.data[0].keys() if res.data else "No data, but table exists")
        
        # Check if 7021334895 is in admin_ids concept or just try to insert a test
        print("Connection Successful ✅")
    except Exception as e:
        print(f"DB Error: {e}")

if __name__ == "__main__":
    asyncio.run(debug_db())
