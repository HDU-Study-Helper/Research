"""Single-attempt SSO verification. Credentials enter through stdin only.
No cookies, tokens, password or raw authenticated pages are persisted.
Normal redirects are inspected individually; HTTP ticket forwarding is refused.
"""
import base64
import json
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, parse_qsl
from datetime import datetime, timezone
from pathlib import Path
import requests
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7
from inspect_flow import HEADERS, safe_url

ROOT = Path(__file__).resolve().parent
SSO = 'https://sso.hdu.edu.cn/login'
JW_LOGIN = 'https://newjw.hdu.edu.cn/jwglxt/xtgl/login_slogin.html'
MENU = 'https://newjw.hdu.edu.cn/jwglxt/xtgl/index_initMenu.html?jsdm=xs&echarts=1'

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.current = None
        self.tokens = {}
        self.scripts = []
        self.script = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id') in ['login-page-flowkey', 'login-croypto']:
            self.current = a['id']
        if tag == 'script':
            self.script = True
    def handle_endtag(self, tag):
        if tag == 'p':
            self.current = None
        if tag == 'script':
            self.script = False
    def handle_data(self, data):
        if self.current:
            self.tokens[self.current] = self.tokens.get(self.current, '') + data
        if self.script:
            self.scripts.append(data)

class Stop(Exception):
    pass

class Run:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update(HEADERS)
        self.record = {'utc': datetime.now(timezone.utc).isoformat(), 'steps': [], 'credential_posts': 0}
    def request(self, method, url, **kwargs):
        p = urlsplit(url)
        if p.scheme != 'https':
            self.record['blocked_redirect'] = safe_url(url)
            raise Stop('non_https_redirect_not_followed')
        if p.hostname not in ['sso.hdu.edu.cn', 'newjw.hdu.edu.cn'] or p.username or p.password:
            raise Stop('unexpected_redirect_origin')
        r = self.s.request(method, url, allow_redirects=False, timeout=(15,30), **kwargs)
        step = {'method': method, 'url': safe_url(url), 'status': r.status_code, 'cookie_names': list(r.cookies.keys())}
        if 'Location' in r.headers:
            step['location'] = safe_url(urljoin(url, r.headers['Location']))
        self.record['steps'].append(step)
        if r.status_code in [403, 429] or r.status_code >= 500:
            raise Stop('http_error_stop')
        return r
    def follow(self, r):
        for _ in range(6):
            if r.status_code not in [301,302,303,307,308]:
                return r
            if r.request.method == 'POST' and r.status_code in [307,308]:
                raise Stop('post_replay_redirect_not_followed')
            dest = urljoin(r.url, r.headers.get('Location',''))
            r = self.request('GET', dest)
        raise Stop('redirect_limit')
    def execute(self, credentials):
        # Use the exact service observed in the official redirect chain.
        # Submission stays on HTTPS; follow() refuses any HTTP callback.
        candidates = ['https://sso.hdu.edu.cn/login?service=http%3A%2F%2Fnewjw.hdu.edu.cn%2Fsso%2Fdriot4login']
        self.record['official_sso_links'] = [safe_url(c) for c in candidates]
        if candidates:
            entry = candidates[0].replace('&amp;', '&')
            services = [v for k,v in parse_qsl(urlsplit(entry).query) if k == 'service']
            if len(services) != 1:
                raise Stop('ambiguous_service')
            service = services[0]
            self.record['service'] = safe_url(service)
            if urlsplit(service).hostname != 'newjw.hdu.edu.cn':
                raise Stop('unexpected_service')
        else:
            raise Stop('official_sso_link_not_found_no_guessing')
        page = self.follow(self.request('GET', entry))
        parser = Parser()
        parser.feed(page.text)
        js = '\n'.join(parser.scripts)
        self.record['crypto_indicators'] = {k: k in js for k in ['CryptoJS', 'ECB', 'Pkcs7', 'croypto', 'UsernamePassword']}
        # Only proceed with the expected current-page algorithm, not stale source assumptions.
        self.record['crypto_basis'] = 'two reviewed public implementations; current page dynamically loads loginNew.js; current algorithm not independently confirmed'
        if any(x in page.text.lower() for x in ['accountlocked', 'too many requests']):
            raise Stop('risk_indicator')
        execution = parser.tokens.get('login-page-flowkey','').strip()
        crypto = parser.tokens.get('login-croypto','').strip()
        if not execution or not crypto:
            raise Stop('missing_flow_tokens')
        key = base64.b64decode(crypto, validate=True)
        pad = PKCS7(128).padder()
        padded = pad.update(credentials['password'].encode()) + pad.finalize()
        enc = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
        password = base64.b64encode(enc.update(padded)+enc.finalize()).decode()
        form = {'username':credentials['username'], 'password':password, 'execution':execution, 'croypto':crypto, 'type':'UsernamePassword', '_eventId':'submit', 'geolocation':'', 'captcha_code':''}
        if not credentials.get('username') or not credentials.get('password'):
            raise Stop('preflight_only_no_credentials_supplied')
        self.record['credential_posts'] += 1
        r = self.follow(self.request('POST', entry, data=form, headers={'Referer':entry}))
        if urlsplit(r.url).hostname == 'sso.hdu.edu.cn':
            raise Stop('remained_at_sso_after_single_attempt')
        menu = self.follow(self.request('GET', MENU))
        text = menu.text
        self.record['menu_checks'] = {
            'expected_host':urlsplit(menu.url).hostname == 'newjw.hdu.edu.cn',
            'menu_path':urlsplit(menu.url).path.endswith('/index_initMenu.html'),
            'platform_title':'杭州电子科技大学本科教学管理服务平台' in text,
            'login_page': 'login_slogin' in urlsplit(menu.url).path or 'login-page-flowkey' in text,
        }
        c = self.record['menu_checks']
        self.record['result'] = 'menu_verified' if c['expected_host'] and c['menu_path'] and c['platform_title'] and not c['login_page'] else 'menu_not_confirmed'

def main():
    run = Run()
    try:
        credentials = json.load(sys.stdin)
        run.execute(credentials)
    except Stop as e:
        run.record['result'] = str(e)
    except Exception as e:
        # Exception text may contain tokenized URLs; record class only.
        run.record['result'] = 'exception_stop'
        run.record['error_type'] = type(e).__name__
    finally:
        run.s.cookies.clear()
        run.s.close()
    (ROOT/'evidence'/'authorization-check.json').write_text(json.dumps(run.record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(run.record,ensure_ascii=False,indent=2))

if __name__ == '__main__':
    main()
