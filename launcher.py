import subprocess
import time
import sys
import os

def run_everything():
    print("🚀 Conflict-ni bartaraf qiluvchi launcher ishlamoqda...")
    
    # 1. Saytni yoqamiz
    p2 = subprocess.Popen([sys.executable, "web_server.py"])
    
    # 2. Botni yoqishdan oldin biroz kutamiz (Eski ulanishlar uzilishi uchun)
    print("⏳ Eski ulanishlarni o'chirish kutilmoqda (10 sekund)...")
    time.sleep(10)
    
    print("🎬 Kino bot yoqilmoqda...")
    p1 = subprocess.Popen([sys.executable, "main.py"])
    
    try:
        while True:
            time.sleep(20)
            if p1.poll() is not None:
                p1 = subprocess.Popen([sys.executable, "main.py"])
            if p2.poll() is not None:
                p2 = subprocess.Popen([sys.executable, "web_server.py"])
    except KeyboardInterrupt:
        p1.terminate()
        p2.terminate()

if __name__ == "__main__":
    run_everything()
