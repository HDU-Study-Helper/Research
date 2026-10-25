"""Collect public repository search and revision metadata; no account access."""
import json, pathlib, urllib.request, urllib.parse, subprocess, datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
queries = ['"U校园"', '"U校园AI"', 'unipus', '"uai.unipus.cn"', 'ucampus', 'unipus homework', 'unipus notice']
results = []
for q in queries:
    url = 'https://api.github.com/search/repositories?' + urllib.parse.urlencode({'q': q, 'per_page': 50})
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'public-unipus-research', 'Accept': 'application/vnd.github+json'})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        results.append({'query': q, 'url': url, 'data': data})
        print(q, data.get('total_count'), [x['full_name'] for x in data.get('items', [])])
    except Exception as e:
        results.append({'query': q, 'url': url, 'error': str(e)})
        print(q, str(e))
(ROOT/'raw'/'github-repository-search.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
metadata = []
for repo in sorted((ROOT/'repos').iterdir()):
    if not (repo/'.git').exists(): continue
    record = {'local_dir': repo.name}
    for key, cmd in [('remote', ['git','remote','get-url','origin']), ('revision', ['git','rev-parse','HEAD']), ('commit', ['git','log','-1','--format=%cI %s'])]:
        result = subprocess.run(cmd, cwd=repo, text=True, capture_output=True)
        record[key] = result.stdout.strip() if result.returncode == 0 else {'exit_code':result.returncode,'error':result.stderr.strip()}
    metadata.append(record)
(ROOT/'raw'/'repository-revisions.json').write_text(json.dumps({'collected_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'repositories':metadata},ensure_ascii=False,indent=2))
