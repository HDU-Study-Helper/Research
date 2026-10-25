"""Fetch only the two explicitly supplied public entry pages, without redirects.
No credentials or cookies are written. Run from this directory.
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import re
import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'evidence'
OUT.mkdir(exist_ok=True)
TARGETS = {
    'sso': 'https://sso.hdu.edu.cn/login',
    'jw': 'https://newjw.hdu.edu.cn/jwglxt/xtgl/index_initMenu.html?jsdm=xs&_t=1792859787483&echarts=1',
}
records = []
for name, url in TARGETS.items():
    try:
        r = requests.get(url, timeout=(15, 30), allow_redirects=False)
        text = r.text
        # Public login pages may contain per-request form tokens.
        text = re.sub(r'(<input\b[^>]*\bname=[\"\'](?:execution|lt|csrf[^\"\']*)[\"\'][^>]*\bvalue=[\"\'])[^\"\']*', r'\1[REDACTED]', text, flags=re.I)
        (OUT / f'{name}-entry.html').write_text(text, encoding='utf-8')
        record = {'name': name, 'url': url, 'utc': datetime.now(timezone.utc).isoformat(), 'status': r.status_code, 'headers': {k:v for k,v in r.headers.items() if k.lower() in {'location','content-type','server'}}, 'cookie_names': list(r.cookies.keys()), 'bytes': len(r.content)}
    except requests.RequestException as e:
        record = {'name': name, 'url': url, 'error': type(e).__name__, 'detail': str(e)}
    records.append(record)
    print(json.dumps(record, ensure_ascii=False))
(OUT / 'entry-metadata.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
