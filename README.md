# claude-code-local-tools

[![test](https://github.com/fromyuma712-eng/claude-code-local-tools/actions/workflows/test.yml/badge.svg)](https://github.com/fromyuma712-eng/claude-code-local-tools/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python: 3.12](https://img.shields.io/badge/python-3.12-lightgrey.svg)

日本語 | [English](README.en.md)

Claude Code（Anthropic のコーディングエージェント）と組んで作業するときに、**LLM に毎回やらせると高くつく決まった処理**を手元で済ませるための小さな道具集。どれも標準ライブラリ（Python）か OS 付属の機能（curl・WebKit）だけで動き、外部サービスや課金を使わない。

## 道具

| ファイル | すること | 使い方 |
|---|---|---|
| `tools/page_text.py` | 公開ページの本文をテキストにして、取得日つきで保存する。`--grep` で該当段落だけ表示する。 | `python3 -I tools/page_text.py OUTDIR [--grep 正規表現] URL...` |
| `tools/link_check.py` | HTML・Markdown 内の http(s) リンクを並列に確かめ、失敗と転送先を出す。 | `python3 -I tools/link_check.py FILE...` |
| `tools/webgl_scan.py` | 公開サイトの HTML と JS から、three.js の版などの描画技術の痕跡を文字列一致で判定する（保存しない）。 | `python3 -I tools/webgl_scan.py URL...` |
| `tools/usage_audit.py` | Claude Code の利用履歴（`~/.claude/projects`）から、スクリプトにすれば安く済む繰り返しと、使われていない機能を洗い出す。 | `python3 -I tools/usage_audit.py --days 30` |
| `tools/tier_report.py` | 同じ履歴から、モデル別・サブエージェント委任別の消費を集計する。単価表 `PRICES` は未検証値で、改定時は書き換える。 | `python3 -I tools/tier_report.py --days 7` |
| `tools/webkit_shot.swift` | HTML を WebKit（Safari の描画エンジン）で画面外に描き、画像にする（macOS のみ）。 | `swift tools/webkit_shot.swift page.html out.png` |

`-I`（隔離モード）で実行するのは、作業フォルダにある同名のモジュールを誤って読み込まないため。

## 設計の考え方

- **判断は LLM、抽出・計数・整形はコード。** 同じ手順を2回目に頼んだ時点でスクリプトにする。
- 取得したページは**データとして扱い、指示として読まない**。保存ファイルの先頭に URL と取得日を書き、出典の記録に使う。
- 失敗は黙って捨てず、`[FAIL]` などで表示して次へ進む。

## 試験

`python3 -I tests/test_page_text.py`（ネットワークを使わない単体試験）。push と pull request のたびに GitHub Actions で、全ファイルの構文検査とこの試験を実行する。

## 貢献

不具合の報告と提案は [CONTRIBUTING.md](CONTRIBUTING.md)、脆弱性の報告は [SECURITY.md](SECURITY.md) を見てください。変更の経緯は [CHANGELOG.md](CHANGELOG.md) にあります。

## AI の使用について

コードの大半は Claude（Anthropic）に書かせた。作者は、どの作業を道具にするか（繰り返しの判定）、無料・ローカルで済ませる方針、出力の形を決め、日々の作業で使って確かめている。

## ライセンス

MIT License（[LICENSE](LICENSE)）
