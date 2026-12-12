"""page_text.to_text の単体試験（ネットワークを使わない）。実行: python3 -I tests/test_page_text.py"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("page_text", os.path.join(HERE, "..", "tools", "page_text.py"))
pt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pt)

failures = 0


def check(label, cond):
    global failures
    print(("ok   " if cond else "FAIL ") + label)
    if not cond:
        failures += 1


html = """<html><head><title>見出しの題</title><style>p{color:red}</style>
<script>var secret = 1;</script></head><body>
<nav>メニュー</nav><header>上端</header>
<article><h2>本文の見出し</h2><p>一段落目&amp;記号</p><p>二段落目</p></article>
<footer>下端</footer></body></html>"""
title, text = pt.to_text(html, "text/html; charset=utf-8")
check("題を取り出す", title == "見出しの題")
check("script を除く", "secret" not in text)
check("style を除く", "color:red" not in text)
check("nav/header/footer を除く", all(w not in text for w in ("メニュー", "上端", "下端")))
check("見出しに ## を付ける", "## 本文の見出し" in text)
check("文字参照を戻す", "一段落目&記号" in text)
check("段落を改行で分ける", text.index("一段落目") < text.index("二段落目") and "\n" in text)

title2, text2 = pt.to_text("plain text body", "text/plain")
check("HTML でない応答はそのまま返す", title2 == "" and text2 == "plain text body")

sys.exit(1 if failures else 0)
