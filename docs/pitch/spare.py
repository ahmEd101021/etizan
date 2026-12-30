"""يعرض النسخة الاحتياطية على 8001 بأنواع ملفات صريحة، لأن سجل ويندوز قد يعطي ملفات ‎.js نوعًا يرفضه المتصفح."""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
class Files(SimpleHTTPRequestHandler):
    extensions_map = SimpleHTTPRequestHandler.extensions_map | {'.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.html': 'text/html'}
    def log_message(self, *a): pass
if __name__ == '__main__': ThreadingHTTPServer(('127.0.0.1', 8001), partial(Files, directory=sys.argv[1])).serve_forever()
