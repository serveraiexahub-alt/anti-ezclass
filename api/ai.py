#!/usr/bin/env python3
"""AI relay for Vercel: POST {provider, ...openai-body} -> provider.

Keys stay on the server: set DEEPSEEK_KEY and OPENROUTER_KEY in the
Vercel project's Environment Variables.
"""
from http.server import BaseHTTPRequestHandler
import json
import os
import urllib.request
import urllib.error

AI_URLS = {
    'openrouter': 'https://openrouter.ai/api/v1/chat/completions',
    'deepseek': 'https://api.deepseek.com/v1/chat/completions',
}


def ai_key(provider):
    provider = 'openrouter' if str(provider).lower().startswith('open') else 'deepseek'
    env = 'OPENROUTER_KEY' if provider == 'openrouter' else 'DEEPSEEK_KEY'
    return (os.environ.get(env) or '').strip(), AI_URLS[provider]


class handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *a):
        pass

    def _json(self, code, obj):
        data = json.dumps(obj).encode('utf-8') if not isinstance(obj, bytes) else obj
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0) or 0)
        body = self.rfile.read(length) if length else b'{}'
        try:
            payload = json.loads(body.decode('utf-8') or '{}')
        except Exception:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}

        provider = payload.pop('provider', 'deepseek')
        key, url = ai_key(provider)
        if not key:
            return self._json(500, {'error': {'message': 'missing ' + str(provider) + ' key on server'}})

        req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={
            'Authorization': 'Bearer ' + key,
            'Content-Type': 'application/json',
            'HTTP-Referer': 'https://discord.com',
            'X-Title': 'Noname Bot',
        }, method='POST')
        try:
            with urllib.request.urlopen(req, timeout=55) as r:
                data, code = r.read(), r.status
        except urllib.error.HTTPError as e:
            data, code = e.read(), e.code
        except Exception as e:
            data, code = json.dumps({'error': {'message': str(e)}}).encode(), 502
        self._json(code, data)
