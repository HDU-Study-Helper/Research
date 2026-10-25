"""One anonymous browser-header comparison. No redirects, retries, or credentials."""
import json
from datetime import datetime, timezone
from pathlib import Path
import requests

url = 'https://sso.hdu.edu.cn/login'
record = {
    'utc': datetime.now(timezone.utc).isoformat(),
    'url': url,
    'method': 'GET',
    'variant': 'fixed browser User-Agent and normal HTML Accept headers',
    'redirects_enabled': False,
    'credentials_submitted': False,
}
try:
    r = requests.get(url, headers={
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }, allow_redirects=False, timeout=(15, 30))
    record.update({
        'status': r.status_code,
        'content_type': r.headers.get('Content-Type'),
        'bytes': len(r.content),
        'cookie_names': list(r.cookies.keys()),
        'has_location': 'Location' in r.headers,
        'body_indicators': {s: s in r.text for s in ['HTTP Proxy', 'Forbidden', 'login-page-flowkey', 'login-croypto']},
    })
except requests.RequestException as exc:
    record.update({'error_type': type(exc).__name__})
out = Path(__file__).resolve().parent / 'evidence' / 'browser-header-comparison.json'
out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(record, ensure_ascii=False))
