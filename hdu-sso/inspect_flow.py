"""Inspect anonymous login form and official teaching-system entry once each.
Only structural metadata is saved; never save tokens, cookie values or HTML.
"""
import json
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qsl
from datetime import datetime, timezone
import requests

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}
ROOT = Path(__file__).resolve().parent

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms, self.scripts, self.links, self.markers = [], [], [], []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'form':
            self.forms.append({'method': a.get('method'), 'action': safe_url(a.get('action', ''))})
        elif tag == 'input':
            self.markers.append({'tag': tag, 'name': a.get('name'), 'type': a.get('type')})
        elif tag == 'script' and a.get('src'):
            self.scripts.append(safe_url(a['src']))
        elif tag == 'a' and a.get('href') and any(t in a['href'].lower() for t in ['sso', 'login', 'cas']):
            self.links.append(safe_url(a['href']))
        if a.get('id') in ['login-page-flowkey', 'login-croypto']:
            self.markers.append({'tag': tag, 'id': a['id']})

def safe_url(url):
    import re
    p = urlsplit(url)
    path = re.sub(r'(?i)(;jsessionid=)[^/;?]*', r'\1[REDACTED]', p.path)
    return {'scheme': p.scheme, 'host': p.hostname, 'path': path, 'query_keys': [k for k, _ in parse_qsl(p.query)]}

def main():
    records = []
    session = requests.Session()
    session.headers.update(HEADERS)
    for name, url in [('sso', 'https://sso.hdu.edu.cn/login'), ('jw', 'https://newjw.hdu.edu.cn/jwglxt/xtgl/index_initMenu.html?jsdm=xs&_t=1792859787483&echarts=1')]:
        try:
            r = session.get(url, allow_redirects=False, timeout=(15, 30))
            p = Page()
            p.feed(r.text)
            row = {'name': name, 'utc': datetime.now(timezone.utc).isoformat(), 'status': r.status_code, 'cookie_names': list(r.cookies.keys()), 'location': safe_url(r.headers['Location']) if 'Location' in r.headers else None, 'forms': p.forms, 'scripts': p.scripts, 'auth_links': p.links, 'markers': p.markers}
            # The official redirect's service identifier is public configuration,
            # but only save it when it has no credential-bearing parameters.
            if 'Location' in r.headers:
                for k, v in parse_qsl(urlsplit(r.headers['Location']).query):
                    if k == 'service' and not urlsplit(v).query and not urlsplit(v).fragment:
                        row['public_service'] = v
            records.append(row)
        except requests.RequestException as e:
            records.append({'name': name, 'error_type': type(e).__name__})
    out = ROOT / 'evidence' / 'flow-structure.json'
    out.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(records, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
