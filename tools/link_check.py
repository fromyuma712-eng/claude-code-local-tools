#!/usr/bin/env python3
"""HTML/Markdown/テキスト内の http(s) リンクの到達性を確認する。使い方: python3 -I tools/link_check.py FILE..."""
import concurrent.futures as cf, html, re, subprocess, sys

def check(url):
    r = subprocess.run(['curl', '-sL', '--compressed', '-m', '25', '-o', '/dev/null',
                        '-A', 'Mozilla/5.0 (Macintosh) link-check', '-w', '%{http_code} %{url_effective}', url],
                       capture_output=True, text=True, errors='replace')
    code, _, final = r.stdout.partition(' ')
    return code, url, final

urls = []
for path in sys.argv[1:]:
    text = open(path, encoding='utf-8').read()
    for u in re.findall(r'(?:href="|\]\()(https?://[^"\s)]+)', text):
        u = html.unescape(u)
        if u not in urls:
            urls.append(u)
with cf.ThreadPoolExecutor(12) as ex:
    rows = list(ex.map(check, urls))
bad = [r for r in rows if r[0] != '200']
moved = [r for r in rows if r[0] == '200' and r[2].rstrip('/') != r[1].rstrip('/')]
print(f'total {len(rows)} / ok {len(rows) - len(bad)} / ng {len(bad)} / redirected {len(moved)}')
for r in bad:
    print('NG', r[0], r[1])
for r in moved:
    print('MOVED', r[1], '->', r[2])
