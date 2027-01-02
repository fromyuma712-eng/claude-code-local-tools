# claude-code-local-tools

[![test](https://github.com/fromyuma712-eng/claude-code-local-tools/actions/workflows/test.yml/badge.svg)](https://github.com/fromyuma712-eng/claude-code-local-tools/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python: 3.12](https://img.shields.io/badge/python-3.12-lightgrey.svg)

[日本語](README.md) | English

Small local tools for routine work that is wasteful to give to an LLM every time, for use alongside Claude Code. They use only the Python standard library or what ships with the OS (curl, WebKit), and no paid services.

## Tools

| File | What it does |
|---|---|
| `tools/page_text.py` | Saves the text of public pages with the date of access |
| `tools/link_check.py` | Checks the http(s) links in HTML and Markdown files |
| `tools/webgl_scan.py` | Looks for traces of rendering libraries such as three.js in a public site |
| `tools/usage_audit.py` | Finds repeated work and unused features in your Claude Code history |
| `tools/tier_report.py` | Totals usage by model and by subagent. The price table is unverified; update it before relying on it |
| `tools/webkit_shot.swift` | Renders HTML off screen with WebKit and saves an image (macOS only) |

## Usage

```bash
python3 -I tools/link_check.py README.md
```

`-I` (isolated mode) keeps Python from importing a module of the same name from the working folder. Messages are in Japanese. See the [Japanese README](README.md) for each command.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Issues in English or Japanese are welcome.

## Use of AI

Most of the code was written by Claude (Anthropic). The author decides what becomes a tool, keeps it free and local, and uses the tools in daily work.

## License

[MIT](LICENSE)
