"""Claude Code の利用履歴を監査し、「コード化すれば安く済む繰り返し」と「使われていない機能」を洗い出す。

使い方:
  python3 -I tools/usage_audit.py             # 直近30日
  python3 -I tools/usage_audit.py --days 14 --top 15

出力: (1) 費用上位セッション (2) ツール／MCP／スキル／サブエージェントの利用回数
      (3) 複数セッションで繰り返されたインライン実行コード (4) 繰り返された依頼の書き出し
金額は API 標準単価換算（tier_report.py と同じ未検証単価）。LLM は使わず、全てローカルで集計する。
"""
import argparse, collections, datetime, glob, json, os, re

PRICES = {"fable": (10, 50, 12.5, 0.25), "opus": (4, 20, 5, 0.20),
          "sonnet": (2, 10, 2.5, 0.10), "haiku": (0.10, 0.50, 0.125, 0.01)}
ROOT = os.path.expanduser("~/.claude/projects")


def fam(model):
    for k in PRICES:
        if k in (model or ""):
            return k


def text_of(m):
    c = m.get("content")
    if isinstance(c, str):
        return c
    return "".join(x.get("text", "") for x in c or [] if isinstance(x, dict))


def tool_group(name):
    if name.startswith("mcp__"):
        parts = name.split("__")
        return "mcp:" + parts[1][:36]
    return name


def inline_sig(cmd):
    """インライン実行（heredoc・-c）の正規化署名。保存済みスクリプト呼出しは対象外。"""
    if re.search(r"(python3?|node|ruby)\s+(-I\s+)?(-\s*<<|-c\s)", cmd) or re.search(r"<<\s*'?\w*EOF", cmd):
        body = re.sub(r"\d+", "N", cmd)
        body = re.sub(r"(['\"]).*?\1", "S", body)
        return re.sub(r"\s+", " ", body)[:120]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--top", type=int, default=12)
    a = ap.parse_args()
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)
    sess = collections.defaultdict(lambda: {"cost": 0.0, "cr": 0.0, "first": None, "dir": ""})
    comp = collections.Counter()
    tools = collections.Counter(); tool_sess = collections.defaultdict(set)
    skills = collections.Counter(); agents = collections.Counter()
    inline = collections.defaultdict(set); inline_n = collections.Counter()
    firsts = collections.defaultdict(set)
    seen = set()
    files = [(f, os.path.basename(f)[:-6], False) for f in glob.glob(f"{ROOT}/*/*.jsonl")]
    files += [(f, os.path.basename(os.path.dirname(os.path.dirname(f))), True)
              for f in glob.glob(f"{ROOT}/*/*/subagents/*.jsonl")]
    for f, sid, sub in files:
        if datetime.datetime.fromtimestamp(os.path.getmtime(f), datetime.timezone.utc) < since:
            continue
        s = sess[sid]
        s["dir"] = s["dir"] or os.path.basename(os.path.dirname(f if not sub else os.path.dirname(os.path.dirname(f))))[-24:]
        for line in open(f, errors="ignore"):
            try:
                d = json.loads(line)
            except Exception:
                continue
            m = d.get("message")
            if not isinstance(m, dict):
                continue
            ts = d.get("timestamp")
            if ts and datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")) < since:
                continue
            if d.get("type") == "user" and not sub and s["first"] is None:
                t = text_of(m).strip()
                if t and not t.startswith("<") and "tool_result" not in str(m.get("content"))[:60]:
                    s["first"] = t.replace("\n", " ")[:70]
                    firsts[re.sub(r"\s+", "", t)[:14]].add(sid)
            if d.get("type") != "assistant":
                continue
            for c in m.get("content") or []:
                if not (isinstance(c, dict) and c.get("type") == "tool_use"):
                    continue
                nm, inp = c.get("name", ""), c.get("input") or {}
                g = tool_group(nm)
                tools[g] += 1; tool_sess[g].add(sid)
                if nm == "Skill":
                    skills[inp.get("skill", "?")] += 1
                if nm in ("Agent", "Task"):
                    agents[inp.get("subagent_type") or "general-purpose"] += 1
                if nm == "Bash":
                    sg = inline_sig(inp.get("command", ""))
                    if sg:
                        inline[sg].add(sid); inline_n[sg] += 1
            u = m.get("usage"); key = (m.get("id"), d.get("requestId"))
            fm = fam(m.get("model"))
            if u and fm and key not in seen:
                seen.add(key)
                p = PRICES[fm]
                v = [u.get("input_tokens") or 0, u.get("output_tokens") or 0,
                     u.get("cache_creation_input_tokens") or 0, u.get("cache_read_input_tokens") or 0]
                s["cost"] += sum(x * y for x, y in zip(v, p)) / 1e6
                for nm_, x, y in zip(("入力", "出力", "キャッシュ書込", "キャッシュ読込"), v, p):
                    comp[nm_] += x * y / 1e6
                s["cr"] += v[3] * p[3] / 1e6
    tot = sum(s["cost"] for s in sess.values()); cr = sum(s["cr"] for s in sess.values())
    print(f"■ 直近{a.days}日 換算合計 ${tot:.2f}（うちキャッシュ読込 ${cr:.2f} = {cr/tot*100:.0f}%）／セッション数 {sum(1 for s in sess.values() if s['cost']>0)}")
    print("  内訳:", "／".join(f"{k} ${v:.0f}({v/tot*100:.0f}%)" for k, v in comp.most_common()))
    print("\n■ 費用上位セッション（費用｜キャッシュ読込比｜最初の依頼）")
    for sid, s in sorted(sess.items(), key=lambda kv: -kv[1]["cost"])[:a.top]:
        print(f"  ${s['cost']:6.2f} | {s['cr']/s['cost']*100 if s['cost'] else 0:3.0f}% | {s['first'] or '-'}")
    print("\n■ ツール利用（回数／セッション数）上位")
    for g, n in tools.most_common(28):
        print(f"  {n:5d} / {len(tool_sess[g]):3d}  {g}")
    print("\n■ Skill 呼出し:", dict(skills.most_common()) or "なし")
    print("■ サブエージェント:", dict(agents.most_common()) or "なし")
    print("\n■ 複数セッションで繰り返されたインライン実行コード（保存すれば再利用できる）")
    rep = [(len(v), inline_n[k], k) for k, v in inline.items() if len(v) >= 2]
    for ns, n, k in sorted(rep, reverse=True)[:12]:
        print(f"  {ns}セッション/{n}回  {k}")
    if not rep:
        print("  なし")
    print("\n■ 繰り返された依頼の書き出し（3セッション以上）")
    for k, v in sorted(firsts.items(), key=lambda kv: -len(kv[1])):
        if len(v) >= 3:
            print(f"  {len(v)}件  {k}…")


if __name__ == "__main__":
    main()
