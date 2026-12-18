import threading
import queue
from http.server import BaseHTTPRequestHandler, HTTPServer
import time

AUDIO_QUEUE = queue.Queue()

class AudioStreamHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/stream'):
            self.send_response(200)
            self.send_header('Content-type', 'audio/mpeg')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'keep-alive')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            while True:
                try:
                    # Block until an audio chunk is available
                    chunk = AUDIO_QUEUE.get(timeout=10)
                    if chunk == b"EOS":
                        break
                    if chunk:
                        self.wfile.write(chunk)
                        self.wfile.flush()
                except queue.Empty:
                    # Keep-alive or terminate if timeout
                    break
                except Exception as e:
                    print(f"Stream interrupted: {e}")
                    break
        else:
            self.send_response(404)
            self.end_headers()
            
    def log_message(self, format, *args):
        pass # Suppress logs
        
def start_server(port=8509):
    server = HTTPServer(('0.0.0.0', port), AudioStreamHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server
