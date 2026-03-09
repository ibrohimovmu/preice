"""
Precise Ed-Tech + FilmFlow — Unified Deployment to HF Space
"""
from huggingface_hub import HfApi
import os, sys

HF_TOKEN = os.getenv("HF_TOKEN")
if not HF_TOKEN:
    print("❌ HF_TOKEN not found in environment!")
    sys.exit(1)

api = HfApi(token=HF_TOKEN)

print(f"🚀 Deploying UNIFIED Ed-Tech & FilmFlow 2.0 to {REPO_ID}...")

def upload(local, remote=None, folder=False):
    remote = remote or local
    try:
        if folder:
            api.upload_folder(folder_path=local, path_in_repo=remote, repo_id=REPO_ID, repo_type=REPO_TYPE)
            print(f"  📁 Uploaded folder: {local}/")
        else:
            api.upload_file(path_or_fileobj=local, path_in_repo=remote, repo_id=REPO_ID, repo_type=REPO_TYPE)
            print(f"  📄 Uploaded: {local}")
    except Exception as e:
        err = str(e)
        if "No files have been modified" in err or "already" in err.lower():
            print(f"  ⏭  Unchanged: {local}")
        else:
            print(f"  ❌ Error {local}: {err[:80]}")

# Core files
for f in ["app.py", "config.py", "Dockerfile", "requirements.txt", "Procfile"]:
    if os.path.exists(f): upload(f)

# Folders
for folder in ["static", "database", "handlers", "keyboards", "services", "utils", "data"]:
    if os.path.exists(folder): upload(folder, folder, folder=True)

print("✅ Deployment COMPLETE! Check: https://huggingface.co/spaces/ibrohmwvgmai/filmflowbot")
