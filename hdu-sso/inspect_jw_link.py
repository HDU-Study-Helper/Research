"""Inspect official anonymous login page for authentication navigation only."""
import json,re
from pathlib import Path
from html.parser import HTMLParser
import requests
from inspect_flow import HEADERS,safe_url
class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.items=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ['a','script','form']:
            self.items.append({'tag':tag,'href':safe_url(a.get('href','')),'src':safe_url(a.get('src','')),'action':safe_url(a.get('action','')),'onclick':a.get('onclick','') if 'sso' in a.get('onclick','').lower() else None})
r=requests.get('https://newjw.hdu.edu.cn/jwglxt/xtgl/login_slogin.html',headers=HEADERS,allow_redirects=False,timeout=(15,30))
p=P();p.feed(r.text)
# Public URL literals only, never page text or dynamic parameter values.
links=re.findall(r'(?:https?://[^\s\"\'<>]+|[\"\'](/[^\"\'<>]*sso[^\"\'<>]*)[\"\'])',r.text)
row={'status':r.status_code,'elements':p.items,'sso_path_literals':[safe_url(x) for x in links if x]}
(ROOT:=Path(__file__).resolve().parent/'evidence'/'jw-login-navigation.json').write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(row,ensure_ascii=False,indent=2))
