"""Claude Code の利用履歴から、モデル別・委任別の消費を集計する。

使い方:
  python3 -I tools/tier_report.py            # 直近7日
  python3 -I tools/tier_report.py --days 30  # 直近30日
  python3 -I tools/tier_report.py --session <session-id>

金額は API 標準単価での換算(定額プランの請求額ではない)。単価は検索結果に基づく
未検証値のため、改定時は PRICES を更新すること。Claude Code の履歴のみが対象で、
claude.ai のチャットは含まない。
"""
import argparse, collections, datetime, glob, json, os

# USD / MTok: (入力, 出力, キャッシュ書込5分, キャッシュ読込)  ※2026-10-31 時点・未検証
PRICES = {
    "fable": (10, 50, 12.5, 0.25),
    "opus": (4, 20, 5, 0.20),
    "sonnet": (2, 10, 2.5, 0.10),
    "haiku": (0.10, 0.50, 0.125, 0.01),
}
ROOT = os.path.expanduser("~/.claude/projects")


def family(model):
    for k in PRICES:
        if k in (model or ""):
            return k
    return None


def cost(fam, u):
    p = PRICES[fam]
    return (u[0] * p[0] + u[1] * p[1] + u[2] * p[2] + u[3] * p[3]) / 1e6


def first_prompt(path):
    for line in open(path, errors="ignore"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        m = d.get("message")
        if d.get("type") == "user" and isinstance(m, dict):
            c = m.get("content")
            t = c if isinstance(c, str) else "".join(x.get("text", "") for x in c if isinstance(x, dict))
            t = t.strip()
            if t and not t.startswith("<"):
                return t.replace("\n", " ")[:40]
    return "-"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--session")
    a = ap.parse_args()
    since = None if a.session else datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)

    files = []  # (path, session_id, is_subagent)
    for f in glob.glob(f"{ROOT}/*/*.jsonl"):
        files.append((f, os.path.basename(f)[:-6], False))
    for f in glob.glob(f"{ROOT}/*/*/subagents/*.jsonl"):
        files.append((f, os.path.basename(os.path.dirname(os.path.dirname(f))), True))

    seen = set()
    by = collections.defaultdict(lambda: [0, 0, 0, 0])      # (family, role) -> tokens
    sess = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0]))
    calls = collections.Counter()
    sess_calls = collections.Counter()
    paths = {}
    unknown = set()

    for f, sid, sub in files:
        if a.session and sid != a.session:
            continue
        if since and datetime.datetime.fromtimestamp(os.path.getmtime(f), datetime.timezone.utc) < since:
            continue
        paths.setdefault(sid, f if not sub else paths.get(sid))
        for line in open(f, errors="ignore"):
            if '"assistant"' not in line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            m = d.get("message")
            if d.get("type") != "assistant" or not isinstance(m, dict):
                continue
            ts = d.get("timestamp")
            if since and ts:
                if datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")) < since:
                    continue
            for c in m.get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task"):
                    st = (c.get("input") or {}).get("subagent_type") or "general-purpose"
                    calls[st] += 1
                    sess_calls[sid] += 1
            u = m.get("usage")
            key = (m.get("id"), d.get("requestId"))
            if not u or key in seen:
                continue
            seen.add(key)
            fam = family(m.get("model"))
            if not fam:
                if m.get("model") not in (None, "<synthetic>"):
                    unknown.add(m.get("model"))
                continue
            role = "副" if (sub or d.get("isSidechain")) else "主"
            t = [u.get("input_tokens") or 0, u.get("output_tokens") or 0,
                 u.get("cache_creation_input_tokens") or 0, u.get("cache_read_input_tokens") or 0]
            for i in range(4):
                by[(fam, role)][i] += t[i]
                sess[sid][(fam, role)][i] += t[i]

    total = sum(cost(k[0], v) for k, v in by.items())
    label = f"セッション {a.session}" if a.session else f"直近{a.days}日"
    print(f"■ {label}  API標準単価換算 合計 {total:,.2f} ドル\n")
    if not total:
        return

    print("【モデル×役割別】")
    print(f"{'モデル':<8}{'役割':<4}{'換算(ドル)':>12}{'比率':>8}")
    for k, v in sorted(by.items(), key=lambda x: -cost(x[0][0], x[1])):
        c = cost(k[0], v)
        print(f"{k[0]:<8}{k[1]:<4}{c:>12,.2f}{c / total:>8.1%}")

    fam_cost = collections.Counter()
    for k, v in by.items():
        fam_cost[k[0]] += cost(k[0], v)
    opus = fam_cost["opus"] + fam_cost["fable"]
    print(f"\n【指標】Opus/Fable 比率 {opus / total:.1%}  Haiku 比率 {fam_cost['haiku'] / total:.2%}"
          f"  副エージェント呼出し {sum(calls.values())} 回")
    if calls:
        print("  呼出し内訳:", ", ".join(f"{k}×{n}" for k, n in calls.most_common()))
    if fam_cost["opus"]:
        save = fam_cost["opus"] * 0.5
        print(f"  Opus の主担当分を Sonnet に替えた場合の削減見込み: 約 {save:,.2f} ドル({save / total:.1%})")

    if not a.session:
        print(f"\n【Opus/Fable が主担当のセッション 上位{a.top}(換算額順)】")
        rows = []
        for sid, d in sess.items():
            oc = sum(cost(k[0], v) for k, v in d.items() if k[0] in ("opus", "fable") and k[1] == "主")
            if oc > 0:
                rows.append((oc, sid))
        for oc, sid in sorted(rows, reverse=True)[:a.top]:
            print(f"  {oc:>7.2f}ドル  {sid[:8]}  {first_prompt(paths[sid]) if paths.get(sid) else '-'}")
        if not rows:
            print("  なし")
    if unknown:
        print("\n※ 単価未登録のモデルは除外:", ", ".join(sorted(unknown)))


main()
