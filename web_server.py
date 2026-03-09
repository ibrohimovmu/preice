import http.server
import socketserver
import os

PORT = 7860
DIRECTORY = "."

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

def run():
    # Hugging Face Spaces port 7860 ni talab qiladi
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"🌐 Portfolio saytingiz port {PORT} da ishga tushdi!")
        httpd.serve_forever()

if __name__ == "__main__":
    run()
