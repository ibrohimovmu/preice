# -*- coding: utf-8 -*-
# FILMFLOW LAUNCHER V85-VISIBLE 🛡️🛰️🚀
import subprocess
import sys
import os
import time

def main():
    print("--------------------------------------------------", flush=True)
    print("*** FILMFLOW UNIFIED LAUNCHER V85 ***", flush=True)
    print(f"TIME: {time.ctime()}", flush=True)
    
    # Open log file for bot output, but keep launcher output on STDOUT (visible in HF logs)
    log_file = open("bot_output.log", "w", encoding="utf-8")
    
    cmd = [sys.executable, "-u", "main_v2.py"]
    print(f"[LAUNCHER] Starting Unified Master Server (MODULAR)...", flush=True)
    
    while True:
        try:
            # IMPORTANT: stdout goes to BOTH console and log file via Popen
            # stderr also goes to stdout so we see errors
            proc = subprocess.Popen(
                cmd, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.STDOUT,
                bufsize=1,
                universal_newlines=True
            )
            
            # Tee: read each line, print to console AND write to log
            for line in proc.stdout:
                sys.stdout.write(line)
                sys.stdout.flush()
                log_file.write(line)
                log_file.flush()
            
            proc.wait()
            print(f"Server exited with code {proc.returncode}. Restarting in 10s...", flush=True)
            time.sleep(10)
            
        except Exception as e:
            print(f"LAUNCHER ERROR: {e}", flush=True)
            time.sleep(10)

if __name__ == "__main__":
    main()