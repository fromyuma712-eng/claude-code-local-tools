#!/usr/bin/env python3
"""公開サイトの HTML と JS を読み、描画技術の痕跡を判定する（保存しない）。
使い方: python3 -I tools/webgl_scan.py URL...
判定は文字列一致。「検出なし」は不使用の証明ではない。"""
import concurrent.futures as cf, re, subprocess, sys
from urllib.parse import urljoin, urlparse

# three.js 本体が内包する語（InstancedMesh・contextlost 等）は判定に使わない
SIG = {
    'three.js': r'__THREE__|THREE\.WebGLRenderer',
    'WebGPURenderer': r'WebGPURenderer',
    'OGL': r'unable to create webgl context|ogl/src',
    'PixiJS': r'PIXI\.|__PIXI',
    'Babylon.js': r'BABYLON\.|babylonjs',
    'R3F': r'react-three|R3F:',
    'GSAP': r'gsapVersions|GreenSock',
    'ScrollTrigger': r'ScrollTrigger',
    'Lenis': r'lenisVersion|lenis-smooth|\blenis\b',
    'reduced-motion': r'prefers-reduced-motion',
}
ASSET = r'["\'`/][\w\-.]*\.(ktx2|glb|gltf|drc|exr|hdr|bin|buf|ktx|riv|splat|spz|mp4|webm)(?=["\'`?])'

def get(url):
    r = subprocess.run(['curl', '-sL', '--compressed', '-m', '30', '--max-filesize', '12000000',
                        '-A', 'Mozilla/5.0 (Macintosh) tech-scan', url], capture_output=True)
    return r.stdout.decode('utf-8', 'replace')

def scan(site):
    page = get(site)
    host = urlparse(site).netloc
    def links(text, base):
        out = set()
        for m in re.findall(r'(?:src|href)=["\']([^"\']+?\.(?:js|mjs|css)(?:\?[^"\']*)?)["\']', text):
            out.add(urljoin(base, m))
        for m in re.findall(r'["\']((?:\.{0,2}/)?[\w\-./@\[\]~]+\.m?js)["\']', text):
            u = urljoin(base, m)
            if '/' in m:
                out.add(u)
        return out
    queue, seen, texts, total = list(links(page, site)), set(), [page], len(page)
    for _ in range(2):
        batch = [u for u in queue if u not in seen and not re.search(r'google|gtag|analytics|hotjar|sentry', u)][:40]
        seen.update(batch)
        queue = []
        with cf.ThreadPoolExecutor(8) as ex:
            for u, t in zip(batch, ex.map(get, batch)):
                if not t or t.lstrip()[:9].lower() == '<!doctype' or total > 30_000_000:
                    continue
                texts.append(t); total += len(t)
                queue += links(t, u)
    body = '\n'.join(texts)
    found = [k for k, p in SIG.items() if re.search(p, body)]
    rev = ''
    m = re.search(r'detail:\{revision:([\w$]+)\}', body)
    if m:
        v = re.search(r'(?<![\w$])' + re.escape(m.group(1)) + r'\s*=\s*["\'](\d{2,3}(?:dev)?)["\']', body)
        rev = v.group(1) if v else '?'
    assets = {}
    for ext in re.findall(ASSET, body):
        assets[ext] = assets.get(ext, 0) + 1
    return site, len(texts) - 1, total, rev, found, assets

for s in sys.argv[1:]:
    site, n, total, rev, found, assets = scan(s)
    a = ' '.join(f'{k}:{v}' for k, v in sorted(assets.items(), key=lambda x: -x[1]))
    print(f'{site}\n  files={n} chars={total / 1e6:.1f}M three_r={rev or "-"}\n  libs: {", ".join(found) or "(none)"}\n  asset-refs: {a or "(none)"}')
