import os
import sys
import time
import asyncio

# Aggressive Start Log
print("🔥 [BOOTLOADER] SYSTEM STARTING...", flush=True)
print(f"🔥 [BOOTLOADER] Python Version: {sys.version}", flush=True)

async def run_with_retry(name, coro_func):
    """Run a bot with infinite retries and backoff for network/DNS errors 🛡️"""
    backoff = 5
    while True:
        try:
            print(f"🚀 [BOOTLOADER] Starting {name}...", flush=True)
            await coro_func()
        except Exception as e:
            print(f"⚠️ [BOOTLOADER] {name} Error: {e}. Retrying in {backoff}s...", flush=True)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60) # Max 1 minute backoff

async def run_all():
    # 🕒 1. Network Warm-up (Important for HF Spaces DNS)
    print("🕒 [BOOTLOADER] Waiting 15s for network/DNS to warm up...", flush=True)
    await asyncio.sleep(15)
    
    print("🔥 [BOOTLOADER] Importing bot modules...", flush=True)
    import main
    import flowsafe_bot
    
    print("🚀 [BOOTLOADER] Launching Parallel Bots...", flush=True)
    # Run both bots as concurrent tasks with individual retry loops
    await asyncio.gather(
        run_with_retry("FilmFlow", main.main),
        run_with_retry("FlowSafe", flowsafe_bot.start_flowsafe)
    )

if __name__ == "__main__":
    try:
        asyncio.run(run_all())
    except Exception as e:
        print(f"🔥 [BOOTLOADER] FATAL: {e}", flush=True)
