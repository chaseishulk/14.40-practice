# file: loader.py
# serves exploit page + auto-sends etaHEN when elfldr comes up
# usage: python loader.py --ip <ps5-ip>
# handles: HTTP server on :8080 + payload delivery on :9021

import http.server
import socketserver
import socket
import threading
import urllib.request
import argparse
import time
import os

PORT      = 8080
ELF_PORT  = 9021
ETAHEN    = 'etaHEN.elf'
ETAHEN_URL = 'https://github.com/LightningMods/etaHEN/releases/latest/download/etaHEN.elf'

# ---- HTTP server ----
class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def do_GET(self):
        # /ready endpoint — exploit.js calls this when chain lands
        if self.path == '/ready':
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'ok')
            # trigger payload delivery
            threading.Thread(
                target=send_payload,
                args=(args.ip,),
                daemon=True
            ).start()
            return
        super().do_GET()

    def log_message(self, fmt, *a):
        print(f'[http] {self.address_string()} {fmt % a}')

# ---- download etaHEN ----
def download_hen():
    if os.path.exists(ETAHEN):
        print(f'[*] etaHEN cached')
        return True
    print(f'[*] downloading etaHEN...')
    try:
        urllib.request.urlretrieve(ETAHEN_URL, ETAHEN)
        print(f'[+] etaHEN ready')
        return True
    except Exception as e:
        print(f'[-] download failed: {e}')
        return False

# ---- wait for elfldr then send ----
def send_payload(ip: str):
    print(f'[*] exploit landed — waiting for elfldr on {ip}:{ELF_PORT}')
    for _ in range(30):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(2)
            s.connect((ip, ELF_PORT))
            s.close()
            print(f'[+] elfldr up — sending etaHEN')
            break
        except:
            time.sleep(1)
    else:
        print(f'[-] elfldr timeout — send manually:')
        print(f'    python loader.py --send-only --ip {ip}')
        return

    # send etaHEN.elf
    data = open(ETAHEN, 'rb').read()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((ip, ELF_PORT))
        total = 0
        while total < len(data):
            sent = s.send(data[total:total+4096])
            if not sent: break
            total += sent
            print(f'\r[*] {total}/{len(data)} bytes', end='', flush=True)
    print(f'\n[+] etaHEN sent — check PS5 for notification')

# ---- get LAN IP ----
def get_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        return s.getsockname()[0]
    except:
        return '127.0.0.1'
    finally:
        s.close()

# ---- main ----
parser = argparse.ArgumentParser()
parser.add_argument('--ip', required=True, help='PS5 IP address')
parser.add_argument('--send-only', action='store_true',
                    help='skip serve, just send etaHEN')
args = parser.parse_args()

if not download_hen():
    exit(1)

if args.send_only:
    send_payload(args.ip)
else:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print(f'[*] PS5 browser → http://{get_ip()}:{PORT}/')
    print(f'[*] auto-sends etaHEN when exploit lands')
    with socketserver.TCPServer(('', PORT), Handler) as srv:
        srv.serve_forever()
