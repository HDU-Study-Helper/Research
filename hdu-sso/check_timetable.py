"""Single SSO login, HTTPS-only callback attempt, one read-only timetable POST.
Uses the endpoint and parameter mapping reviewed in openschoolcn/zfn_api.
Only response structure and counts are saved; no personal course data or secrets.
"""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from verify_auth import Run, Stop

class TimetableRun(Run):
    def request(self, method, url, **kwargs):
        p = urlsplit(url)
        if p.scheme == 'http' and p.hostname == 'newjw.hdu.edu.cn' and (p.path.split(';', 1)[0] == '/sso/driot4login' or p.path in ['/jwglxt/ticketlogin', '/jwglxt/xtgl/index_initMenu.html']) and not p.username and not p.password:
            self.record['callback_transport_upgraded_to_https'] = True
            url = urlunsplit(('https', p.netloc, p.path, p.query, ''))
        return super().request(method, url, **kwargs)

    def execute(self, credentials):
        super().execute(credentials)
        if self.record.get('result') != 'menu_verified':
            raise Stop('menu_not_verified_no_timetable_request')
        url = 'https://newjw.hdu.edu.cn/jwglxt/kbcx/xskbcx_cxXsKb.html?gnmkdm=N2151'
        r = self.request('POST', url, data={'xnm':'2026','xqm':'3'}, headers={'Referer':'https://newjw.hdu.edu.cn/jwglxt/xtgl/index_initMenu.html?jsdm=xs','X-Requested-With':'XMLHttpRequest'})
        summary = {'year':2026, 'term':1, 'xnm':'2026', 'xqm':'3', 'status':r.status_code, 'content_type':r.headers.get('Content-Type')}
        self.record['timetable'] = summary
        if r.status_code != 200:
            raise Stop('timetable_non_200')
        try:
            payload = r.json()
        except ValueError:
            raise Stop('timetable_not_json')
        if not isinstance(payload,dict):
            raise Stop('timetable_unexpected_json_type')
        summary['response_keys'] = sorted(payload.keys())
        courses = payload.get('kbList')
        summary['kbList_is_list'] = isinstance(courses,list)
        if not isinstance(courses,list):
            raise Stop('timetable_list_missing')
        summary['course_entries'] = len(courses)
        summary['course_field_names'] = sorted({k for item in courses if isinstance(item,dict) for k in item})
        summary['expected_fields_present'] = {k:all(isinstance(i,dict) and k in i for i in courses) if courses else None for k in ['kcmc','xqj','jc','zcd','cdmc','xm']}
        summary['practice_entries'] = len(payload.get('sjkList',[])) if isinstance(payload.get('sjkList'),list) else None
        self.record['result'] = 'timetable_read_success' if courses else 'timetable_empty_for_requested_term'

def main():
    run = TimetableRun()
    try:
        run.execute(json.load(sys.stdin))
    except Stop as e:
        run.record['result'] = str(e)
    except Exception as e:
        run.record.update(result='exception_stop',error_type=type(e).__name__)
    finally:
        run.s.cookies.clear()
        run.s.close()
    path = Path(__file__).resolve().parent/'evidence'/'timetable-check.json'
    path.write_text(json.dumps(run.record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(run.record,ensure_ascii=False,indent=2))

if __name__ == '__main__':
    main()
