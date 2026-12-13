#!/usr/bin/env python3
"""Tokens, sessions and time per role and model tier, from Claude Code transcripts (read-only).

usage_scan.py --match 'my_project_folder_name' [--projects-dir ~/.claude/projects] [--sessions ab12cd34,...] [--out usage.json] [--cost]

* helper sessions: every <projects-dir>/**/subagents/*.jsonl whose FIRST prompt matches --match (regex);
* lead sessions: top-level transcripts whose file name starts with one of --sessions (optional);
* role: taken from a first line "ROLE: <role> ..." (the briefs of this kit start so), else from a pattern list, else 'other';
* streamed message blocks are de-duplicated by message id, taking the largest usage record.
Prices: server/prices.json (edit to current list prices). Output tiers are the model id without 'claude-'.
"""
import argparse, collections, datetime as dt, glob, json, os, re, sys

FIELDS = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]
FALLBACK = [("lean", r"Lean 4|Lean worker|Lean-check"), ("juror", r"\bjuror\b"), ("attacker", r"attacker"), ("referee", r"referee"),
            ("global_reader", r"global reader"), ("scout", r"literature scout"), ("hunter", r"hunter|falsif"),
            ("writer", r"writer|typesetter"), ("prover", r"prover")]


def role_of(text):
    m = re.match(r"\s*ROLE:\s*([A-Za-z_ ]+)", text)
    if m:
        return re.sub(r"\s+", "_", m.group(1).strip().lower())[:30]
    head = text[:450]
    for name, pat in FALLBACK:
        if re.search(pat, head, re.I):
            return name
    return "other"


def first_user_text(path):
    for line in open(path, errors="replace"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("type") == "user":
            c = d.get("message", {}).get("content")
            if isinstance(c, list):
                c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
            return c or ""
    return ""


def scan(path):
    msgs, t0, t1 = {}, None, None
    for line in open(path, errors="replace"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        ts = d.get("timestamp")
        if ts:
            try:
                t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                t0 = t if t0 is None or t < t0 else t0
                t1 = t if t1 is None or t > t1 else t1
            except Exception:
                pass
        if d.get("type") != "assistant":
            continue
        m = d.get("message", {}); u = m.get("usage") or {}; mid = m.get("id")
        if not mid:
            continue
        r = msgs.setdefault(mid, {"model": m.get("model"), **{f: 0 for f in FIELDS}})
        for f in FIELDS:
            r[f] = max(r[f], int(u.get(f) or 0))
    return msgs, t0, t1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", required=True, help="regex that the first prompt of a helper session must contain")
    ap.add_argument("--projects-dir", default="~/.claude/projects")
    ap.add_argument("--sessions", default="", help="comma-separated prefixes of lead session files")
    ap.add_argument("--out", default="usage.json")
    ap.add_argument("--cost", action="store_true", help="also print the list-price-equivalent cost")
    a = ap.parse_args()
    root = os.path.expanduser(a.projects_dir)
    agents = []
    for p in glob.glob(f"{root}/**/subagents/*.jsonl", recursive=True):
        txt = first_user_text(p)
        if not re.search(a.match, txt):
            continue
        msgs, t0, t1 = scan(p)
        if not msgs:
            continue
        model = collections.Counter(r["model"] for r in msgs.values()).most_common(1)[0][0]
        agents.append({"file": os.path.basename(p), "model": model, "role": role_of(txt), "turns": len(msgs),
                       "start": t0.isoformat() if t0 else None, "end": t1.isoformat() if t1 else None,
                       **{f: sum(r[f] for r in msgs.values()) for f in FIELDS}})
    lead = []
    for pre in filter(None, a.sessions.split(",")):
        for p in glob.glob(f"{root}/**/{pre}*.jsonl", recursive=True):
            if "/subagents/" in p:
                continue
            msgs, t0, t1 = scan(p)
            by = collections.defaultdict(collections.Counter)
            for r in msgs.values():
                for f in FIELDS:
                    by[r["model"]][f] += r[f]
                by[r["model"]]["turns"] += 1
            lead.append({"session": pre, "by_model": {k: dict(v) for k, v in by.items()}})
    json.dump({"agents": agents, "lead": lead}, open(a.out, "w"))
    print(f"{len(agents)} helper sessions, {len(lead)} lead sessions -> {a.out}")
    rows = collections.defaultdict(lambda: collections.Counter())
    for g in agents:
        k = (g["role"], g["model"].replace("claude-", ""))
        rows[k]["sessions"] += 1
        for f in FIELDS:
            rows[k][f] += g[f]
    for (r, t), c in sorted(rows.items(), key=lambda kv: -kv[1]["output_tokens"]):
        print(f"{r:18s} {t:14s} n={c['sessions']:4d} out={c['output_tokens']/1e6:8.2f}M cache_read={c['cache_read_input_tokens']/1e9:7.2f}G")
    if a.cost:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server"))
        import amr_core
        usage = [{"role": r, "tier": t, "input": c["input_tokens"], "output": c["output_tokens"],
                  "cache_write": c["cache_creation_input_tokens"], "cache_read": c["cache_read_input_tokens"]}
                 for (r, t), c in rows.items()]
        known = set(amr_core._prices()["tiers"])
        skipped = sorted({u["tier"] for u in usage} - known)
        out = amr_core.cost([u for u in usage if u["tier"] in known])
        print(json.dumps(out, indent=1))
        if skipped:
            print("tiers without a price (excluded):", skipped)


main()
