#!/usr/bin/env python3
"""Anti EZClass proxy — Vercel Python function (GET/POST /api/p?u=...).

Same behaviour as the Termux server: fetch a page, strip framing headers,
inject stealth + <base>, rewrite links through the proxy (absolute URLs).
"""
from http.server import BaseHTTPRequestHandler
import urllib.request
import urllib.parse
import re
import html
import json
import time
import threading

UA = ('Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36')

SKIP = ('#', 'data:', 'javascript:', 'blob:', 'tel:', 'mailto:', 'about:')

CACHE = {}
CACHE_LOCK = threading.Lock()
CACHE_TTL = 120

_thread = threading.local()


def proxy_base():
    host = getattr(_thread, 'host', '') or 'localhost'
    scheme = getattr(_thread, 'scheme', '') or 'https'
    return scheme + '://' + host


def remember_host(h):
    host = h.headers.get('Host') or h.headers.get('x-forwarded-host') or 'localhost'
    proto = (h.headers.get('X-Forwarded-Proto') or '').strip().lower()
    if proto not in ('http', 'https'):
        proto = 'https'
    _thread.host, _thread.scheme = host, proto


def safe_url(u):
    return urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%~")


def proxify(url, final):
    if not url or url.strip().startswith(SKIP):
        return url
    u = urllib.parse.urljoin(final, url.strip())
    if u.startswith(proxy_base() + '/p') or u.startswith(proxy_base() + '/api/p'):
        return u
    return proxy_base() + '/p?u=' + urllib.parse.quote(u, safe='')


def rewrite_css(s, final):
    s = re.sub(r'url\(\s*(["\']?)([^\)"\']+)\1\s*\)',
               lambda m: 'url(' + proxify(m.group(2), final) + ')', s, flags=re.I)
    s = re.sub(r'@import\s+(["\'])(.+?)\1',
               lambda m: '@import ' + m.group(1) + proxify(m.group(2), final) + m.group(1),
               s, flags=re.I)
    s = re.sub(r'@import\s+url\(\s*(["\']?)([^\)"\']+)\1\s*\)',
               lambda m: '@import url(' + proxify(m.group(2), final) + ')', s, flags=re.I)
    return s


STEALTH = r"""<script>
(function(){
  try{
    Object.defineProperty(document,'hidden',{configurable:true,get:function(){return false}});
    Object.defineProperty(document,'visibilityState',{configurable:true,get:function(){return 'visible'}});
    document.hasFocus=function(){return true};
    var wa=window.addEventListener, da=document.addEventListener;
    window.addEventListener=function(t){ if(/^(blur|focusout|visibilitychange|pagehide|freeze)$/.test(t)) return; return wa.apply(this,arguments); };
    document.addEventListener=function(t){ if(/^(blur|focusout|visibilitychange|pagehide|freeze)$/.test(t)) return; return da.apply(this,arguments); };
    window.onblur=null; document.onvisibilitychange=null; window.onpagehide=null;
    try{ Object.defineProperty(document,'fullscreenElement',{configurable:true,get:function(){return document.documentElement}}); }catch(e){}
    document.exitFullscreen=function(){return Promise.resolve()};
    function viaProxy(u){
      if(typeof u!=='string') return u;
      if(/^(https?:|data:|blob:|javascript:|#$)/i.test(u)) return u;
      if(u.indexOf('/p?u=')===0 || u.indexOf(location.origin+'/p?u=')===0) return u;
      if(u.indexOf('/state')===0) return u;
      var base=window.__AEZ_ORIGIN__||location.href, abs;
      try{ abs=new URL(u,base).href; }catch(e){ return u; }
      if(abs.indexOf(location.origin)===0) return u;
      return location.origin+'/p?u='+encodeURIComponent(abs);
    }
    var of=window.fetch;
    if(of) window.fetch=function(i,o){
      if(typeof i==='string'){ i=viaProxy(i); }
      else if(i && i.url){ try{ var nu=viaProxy(i.url); if(nu!==i.url) i=new Request(nu,i); }catch(e){} }
      return of.call(this,i,o);
    };
    if(window.XMLHttpRequest){
      var oo=XMLHttpRequest.prototype.open;
      XMLHttpRequest.prototype.open=function(m,u){ return oo.call(this,m,viaProxy(u)); };
    }
  }catch(e){}
})();
</script>"""


def build_html(data, final):
    s = data.decode('utf-8', 'replace')
    s = re.sub(r'<base\b[^>]*>', '', s, flags=re.I)

    def attr(m):
        name, q, val = m.group(1), m.group(2), m.group(3)
        if val.strip().startswith(SKIP):
            return m.group(0)
        if name.lower() in ('href', 'action', 'formaction'):
            return '%s=%s%s%s' % (name, q, proxify(val, final), q)
        return m.group(0)

    s = re.sub(r'\b(src|href|action|poster|data|formaction|srcset)\s*=\s*(["\'])(.*?)\2',
               attr, s, flags=re.I)
    s = rewrite_css(s, final)

    base = '<base href="' + html.escape(final, quote=True) + '">'
    base += '<script>window.__AEZ_ORIGIN__=' + json.dumps(final) + ';</script>'
    s = re.sub(r'(http-equiv=["\']refresh["\'][^>]*content=["\'][^"\']*url=)([^"\';]+)',
               lambda m: m.group(1) + proxify(m.group(2), final), s, flags=re.I)
    if re.search(r'<head[^>]*>', s, re.I):
        s = re.sub(r'(<head[^>]*>)', lambda m: m.group(1) + base + STEALTH, s, count=1, flags=re.I)
    else:
        s = base + STEALTH + s
    return s.encode('utf-8')


class handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *a):
        pass

    def _fetch(self, u, body=None, ctype=None):
        req = urllib.request.Request(u, data=body, headers={
            'User-Agent': UA,
            'Accept-Language': 'th,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Encoding': 'identity',
            'Content-Type': ctype or 'application/x-www-form-urlencoded',
        }, method='POST' if body is not None else 'GET')
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.read(), r.headers.get('Content-Type', 'text/html'), r.geturl()

    def _send(self, data, ctype='text/html; charset=utf-8'):
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        remember_host(self)
        p = urllib.parse.urlparse(self.path)
        u = urllib.parse.parse_qs(p.query).get('u', [''])[0]
        if not u:
            self._send(b'{"ok":true}', 'application/json')
            return
        u = safe_url(u)
        now = time.time()
        with CACHE_LOCK:
            hit = CACHE.get(u)
            if hit and now - hit[0] < CACHE_TTL:
                data, ctype, final = hit[1], hit[2], hit[3]
                return self._render(data, ctype, final)
        try:
            data, ctype, final = self._fetch(u)
        except Exception as e:
            return self._err(e)
        with CACHE_LOCK:
            CACHE[u] = (now, data, ctype, final)
            if len(CACHE) > 60:
                for k in list(CACHE)[:20]:
                    CACHE.pop(k, None)
        self._render(data, ctype, final)

    def do_POST(self):
        remember_host(self)
        p = urllib.parse.urlparse(self.path)
        u = urllib.parse.parse_qs(p.query).get('u', [''])[0]
        if not u:
            return self._send(b'{"ok":true}', 'application/json')
        length = int(self.headers.get('Content-Length', 0) or 0)
        body = self.rfile.read(length) if length else b''
        try:
            data, ctype, final = self._fetch(safe_url(u), body=body,
                                             ctype=self.headers.get('Content-Type'))
        except Exception as e:
            return self._err(e)
        self._render(data, ctype, final)

    def _render(self, data, ctype, final):
        try:
            if 'html' in ctype.lower():
                data = build_html(data, final)
            elif 'css' in ctype.lower():
                data = rewrite_css(data.decode('utf-8', 'replace'), final).encode('utf-8')
            self._send(data, ctype)
        except Exception as e:
            self._err(e)

    def _err(self, e):
        page = ('<!doctype html><html lang="th"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<style>body{font-family:system-ui;background:#0b1220;color:#e8eefc;padding:26px;line-height:1.6}'
                '.m{color:#9fb3d1;font-size:13px;word-break:break-all}</style></head><body>'
                '<h3>โหลดเว็บนี้ไม่สำเร็จ</h3><p class="m">เซิร์ฟเวอร์ต่อกับเว็บต้นทางไม่ได้ '
                'หรือเว็บนั้นบล็อกการเข้าถึง</p><p class="m">' + html.escape(str(e)[:300]) +
                '</p></body></html>')
        try:
            self._send(page.encode('utf-8'), 'text/html; charset=utf-8')
        except Exception:
            pass
