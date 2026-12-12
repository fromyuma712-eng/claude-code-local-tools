#!/usr/bin/env python3
"""公開ウェブページの本文をテキストで取り出す（無料・ローカル・認証なし）。

使い方:
  python3 -I tools/page_text.py OUTDIR URL [URL ...]
  python3 -I tools/page_text.py OUTDIR --grep 'pattern' URL ...

- 各 URL を OUTDIR/<連番>_<ホスト>.txt に保存し、題・文字数・保存先を表示する。
- --grep を付けると、正規表現に一致した段落（前後1段落つき）だけを表示する。
- script/style/nav/header/footer/aside を除き、段落単位で改行する。
- 取得日（ローカル日付）をファイル先頭に書く。出典の記録に使う。
取得できないページ（JS 必須・ログイン必須・403）はその旨を表示して次へ進む。
"""
import datetime
import html
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser

SKIP = {"script", "style", "nav", "header", "footer", "aside", "noscript", "svg", "form"}
BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote",
         "tr", "br", "section", "article", "dd", "dt", "figcaption"}
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"


class Extract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.parts = []
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        if tag == "title":
            self._in_title = True
        if tag in BLOCK:
            self.parts.append("\n")
        if tag.startswith("h") and len(tag) == 2 and tag[1].isdigit():
            self.parts.append("## ")

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        if tag == "title":
            self._in_title = False
        if tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if not self.skip:
            self.parts.append(data)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,ja;q=0.8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        ctype = r.headers.get("Content-Type", "")
    m = re.search(r"charset=([\w-]+)", ctype)
    enc = m.group(1) if m else "utf-8"
    return raw.decode(enc, errors="replace"), ctype


def to_text(src, ctype):
    if "html" not in ctype and not src.lstrip().startswith("<"):
        return "", src
    p = Extract()
    p.feed(src)
    text = html.unescape("".join(p.parts))
    lines = [re.sub(r"[ \t ]+", " ", ln).strip() for ln in text.splitlines()]
    out, blank = [], 0
    for ln in lines:
        if ln:
            out.append(ln)
            blank = 0
        elif not blank:
            out.append("")
            blank = 1
    return p.title.strip(), "\n".join(out).strip()


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    outdir, args = argv[1], argv[2:]
    pat = None
    if args[0] == "--grep":
        pat, args = re.compile(args[1], re.I), args[2:]
    os.makedirs(outdir, exist_ok=True)
    today = datetime.date.today().isoformat()
    start = len([f for f in os.listdir(outdir) if f.endswith(".txt")])
    for i, url in enumerate(args, start + 1):
        try:
            src, ctype = fetch(url)
        except Exception as e:  # noqa: BLE001 — 失敗は報告して続ける
            print(f"[FAIL] {url} :: {e}")
            continue
        title, text = to_text(src, ctype)
        host = re.sub(r"[^\w.-]", "_", url.split("/")[2])
        path = os.path.join(outdir, f"{i:02d}_{host}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"URL: {url}\nTITLE: {title}\nFETCHED: {today}\n\n{text}\n")
        print(f"[OK] {len(text):>7} chars  {title[:70]}  -> {path}")
        if pat:
            paras = text.split("\n")
            hit = [j for j, s in enumerate(paras) if pat.search(s)]
            shown = set()
            for j in hit:
                for k in (j - 1, j, j + 1):
                    if 0 <= k < len(paras) and k not in shown and paras[k]:
                        shown.add(k)
                        print(f"   {k}: {paras[k][:400]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
