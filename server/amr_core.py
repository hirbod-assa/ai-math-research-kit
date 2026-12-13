"""Core logic of the ai-math-research kit (no MCP dependency, so it can be tested and scripted).

A project keeps its state in <project>/.amr/ :
  claims.json   registry of claims (statements, frozen flag, version history, status, verdict)
  ledger.md     append-only log, written only through log()
  audits/       one JSON file per Lean audit
The rules of the method are enforced as checks: a frozen statement cannot change without owner approval;
the verdict FULL needs a passed Lean audit AND a recorded rebuild AND a recorded statement comparison; the word
"verified" is reserved for machine-checked code.
"""
from __future__ import annotations
import datetime as dt, hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
from string import Template

KIT = Path(__file__).resolve().parent.parent
SKILL = KIT / "skills" / "ai-math-research"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
FORBIDDEN = ("sorry", "admit", "native_decide", "axiom", "opaque", "unsafe")
KINDS = ("theorem", "proposition", "lemma", "corollary", "example", "remark", "open", "conjecture")
CHANNELS = {"H": "hunted (stated in the literature)", "F": "formulated by the project", "O": "supplied by the owner"}
STATUSES = ("model-refereed", "claimed-unrefereed", "conditional", "Lean-checked", "open")
VERDICTS = ("FULL", "FULL-stronger", "PARTIAL", "SPECIALISED", "CONDITIONAL", "NOT-DONE", "REFUTED",
            "not-attempted", "open")
FULL = ("FULL", "FULL-stronger")


class AmrError(Exception):
    """A rule of the method was violated or the input is invalid (message says which)."""


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _root(path: str) -> Path:
    return Path(path).expanduser().resolve()


def _db_path(path: str) -> Path:
    return _root(path) / ".amr" / "claims.json"


def _load(path: str) -> dict:
    p = _db_path(path)
    if not p.exists():
        raise AmrError(f"no project at {path}: run amr_init first")
    return json.loads(p.read_text())


def _save(path: str, db: dict) -> None:
    p = _db_path(path)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=1, ensure_ascii=False))
    tmp.replace(p)


def _hash(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def log(path: str, entry: str, who: str = "lead") -> str:
    """Append one dated line to the ledger. Only the lead calls this (rule 7)."""
    root = _root(path)
    led = root / ".amr" / "ledger.md"
    if not led.parent.exists():
        raise AmrError(f"no project at {path}: run amr_init first")
    line = f"- {_now()} [{who}] {entry.strip()}\n"
    with led.open("a") as f:
        f.write(line)
    return line.strip()


def init(path: str, title: str, field: str, owner: str = "owner") -> dict:
    root = _root(path)
    if (root / ".amr" / "claims.json").exists():
        raise AmrError(f"project already exists at {root}")
    for d in (".amr/audits", "corpus", "themes", "teams", "lean", "paper"):
        (root / d).mkdir(parents=True, exist_ok=True)
    db = {"title": title, "field": field, "owner": owner, "created": _now(), "claims": {}}
    _save(path, db)
    (root / ".amr" / "ledger.md").write_text(f"# Ledger: {title}\n\nOnly the lead writes here.\n\n")
    log(path, f"project created; field: {field}")
    return {"project": str(root), "created": [".amr/claims.json", ".amr/ledger.md", ".amr/audits/", "corpus/", "themes/",
                                              "teams/", "lean/", "paper/"]}


def add_claim(path: str, label: str, kind: str, statement: str, channel: str, title: str = "", area: str = "",
              family: str = "", status: str = "claimed-unrefereed", context: str = "", why: str = "") -> dict:
    db = _load(path)
    if not re.fullmatch(r"[A-Za-z0-9:_.\-]+", label):
        raise AmrError("label may contain only letters, digits and : _ . -")
    if label in db["claims"]:
        raise AmrError(f"claim {label} exists; use amr_change_statement to edit")
    if kind not in KINDS:
        raise AmrError(f"kind must be one of {KINDS}")
    if channel not in CHANNELS:
        raise AmrError(f"channel must be H (hunted), F (formulated by the project) or O (owner): got {channel!r}")
    if status not in STATUSES:
        raise AmrError(f"status must be one of {STATUSES}")
    if not statement.strip():
        raise AmrError("empty statement")
    db["claims"][label] = {
        "label": label, "kind": kind, "title": title or label, "area": area, "family": family, "channel": channel,
        "statement": statement.strip(), "context": context, "why": why, "status": status,
        "verdict": "open" if kind == "open" else None, "frozen": False, "frozen_hash": None,
        "versions": [{"ts": _now(), "statement": statement.strip(), "by": "lead", "note": "created"}],
        "lean": None, "history": [],
    }
    _save(path, db)
    log(path, f"claim {label} added ({kind}, channel {channel}, status {status})")
    return {"label": label, "channel": CHANNELS[channel]}


def freeze(path: str, label: str, approved_by: str, waive_prior_art_reason: str = "") -> dict:
    """Freeze the exact statement. Needs the name of whoever approved it (the owner) and a recorded prior-art check
    (rule 5: literature check before recording), unless a reason for waiving it is given (for example an imported claim)."""
    if not approved_by.strip():
        raise AmrError("freeze needs approved_by (the owner approves every frozen statement)")
    db = _load(path)
    c = _claim(db, label)
    pa = c.get("prior_art")
    if pa and pa["conclusion"] == "known":
        raise AmrError("prior art says this is KNOWN: attribute it, do not freeze it as ours")
    if pa is None and not waive_prior_art_reason.strip():
        raise AmrError("no prior-art check recorded (amr_record_prior_art); or give waive_prior_art_reason")
    c["frozen"] = True
    c["frozen_hash"] = _hash(c["statement"])
    c["history"].append({"ts": _now(), "event": "frozen", "by": approved_by, "hash": c["frozen_hash"]})
    _save(path, db)
    log(path, f"{label} frozen (hash {c['frozen_hash']}), approved by {approved_by}", who="lead")
    return {"label": label, "hash": c["frozen_hash"]}


def change_statement(path: str, label: str, new_statement: str, owner_approved: bool = False, approved_by: str = "",
                     reason: str = "") -> dict:
    """The owner gate: a frozen statement changes only with explicit owner approval; the old text is kept."""
    db = _load(path)
    c = _claim(db, label)
    if c["frozen"] and not (owner_approved and approved_by.strip()):
        raise AmrError(f"{label} is frozen: a change needs owner_approved=True and approved_by (rule 9). "
                       "Report the proposed change instead; it counts as a failure of the target until approved.")
    if not new_statement.strip():
        raise AmrError("empty statement")
    c["versions"].append({"ts": _now(), "statement": new_statement.strip(), "by": approved_by or "lead",
                          "note": reason or "edited"})
    c["statement"] = new_statement.strip()
    if c["frozen"]:
        c["frozen_hash"] = _hash(c["statement"])
        c["lean"] = None            # a verdict on the old wording no longer applies
        if c["verdict"] in FULL:
            c["verdict"] = None
        c["history"].append({"ts": _now(), "event": "statement changed after freeze", "by": approved_by, "hash": c["frozen_hash"]})
    _save(path, db)
    log(path, f"{label} statement changed ({reason or 'no reason given'}); approved by {approved_by or 'n/a'}; "
              "formal verdict cleared, re-run the audit")
    return {"label": label, "versions": len(c["versions"]), "verdict_cleared": True}


def close_claim(path: str, label: str, reason: str, approved_by: str, attribution: str = "") -> dict:
    """Owner decision: stop working on a claim (known in the literature, dropped after attack, out of scope). Kept in the registry with the
    reason; the scheduler skips it; it is never credited. attribution: where the result is already known, if that is the reason."""
    if not approved_by.strip() or not reason.strip():
        raise AmrError("closing a claim is an owner decision: give reason and approved_by")
    db = _load(path)
    c = _claim(db, label)
    c["closed"] = {"ts": _now(), "reason": reason.strip(), "by": approved_by.strip(), "attribution": attribution.strip()}
    c["history"].append({"ts": _now(), "event": "closed", "by": approved_by, "reason": reason})
    _save(path, db)
    log(path, f"{label} CLOSED by {approved_by}: {reason}" + (f" (known: {attribution})" if attribution else ""))
    return {"label": label, "closed": True}


def _claim(db: dict, label: str) -> dict:
    if label not in db["claims"]:
        raise AmrError(f"unknown claim {label}")
    return db["claims"][label]


def refereed_ok(c: dict) -> bool:
    """A proof is model-refereed iff, for its CURRENT version, a line-by-line referee and an independent-reconstruction referee
    (different sessions, both different from the prover) accepted it and nobody rejected it."""
    pr = c.get("proof")
    if not pr:
        return False
    fresh = [r for r in c.get("reports", []) if r.get("proof_sha") == pr["sha256"] and r["role"] in ("referee_line", "referee_reconstruction")]
    if any(r["verdict"] == "reject" for r in fresh):
        return False
    ok = lambda role: [r for r in fresh if r["role"] == role and r["verdict"] == "accept"]
    a, b = ok("referee_line"), ok("referee_reconstruction")
    return bool(a and b and {r["session"] for r in a + b} .isdisjoint({pr["author"]}) and a[0]["session"] != b[0]["session"])


def set_status(path: str, label: str, kind: str, value: str, evidence: str = "", statement_compared: bool = False,
               rebuilt_by_lead: bool = False, imported_from: str = "") -> dict:
    """Set the pre-formal status (kind='status') or the formal verdict (kind='verdict')."""
    db = _load(path)
    c = _claim(db, label)
    if "verified" in evidence.lower() and not (kind == "verdict" and value in FULL):
        raise AmrError("the word 'verified' is reserved for machine-checked code (rule 12): write model-refereed")
    if kind == "status":
        if value not in STATUSES:
            raise AmrError(f"status must be one of {STATUSES}")
        if value == "model-refereed" and not refereed_ok(c) and not imported_from.strip():
            raise AmrError("model-refereed needs, for the current proof, accepted line-by-line and independent-reconstruction referee reports "
                           "from two different sessions, neither the prover (amr_submit_report); or imported_from naming the earlier record")
        if value == "Lean-checked" and not (c["lean"] and c["lean"].get("ok")):
            raise AmrError("Lean-checked needs a passed amr_lean_audit for this claim")
        c["status"] = value
    elif kind == "verdict":
        if value not in VERDICTS:
            raise AmrError(f"verdict must be one of {VERDICTS}")
        if value in FULL:
            a = c["lean"]
            if not (a and a.get("ok") and a.get("compiled")):
                raise AmrError("FULL needs a passed Lean audit that compiled the file and checked the axioms (amr_lean_audit "
                               "with compile=True)")
            if not rebuilt_by_lead:
                raise AmrError("FULL needs rebuilt_by_lead=True: the lead rebuilds every result from source (rule 3)")
            if not statement_compared:
                raise AmrError("FULL needs statement_compared=True: the lead compared the formal statement with the printed one")
            if not c["frozen"]:
                raise AmrError("FULL on an unfrozen statement is meaningless: freeze it first")
        if value == "REFUTED" and not statement_compared:
            raise AmrError("REFUTED needs statement_compared=True: compare the flagged statement with the printed claim first "
                           "(most bulk 'refuted' flags are not defects)")
        if value in ("CONDITIONAL", "PARTIAL", "SPECIALISED") and not evidence.strip():
            raise AmrError(f"{value} needs evidence: name the hypothesis / the proved sentences / how it is narrower")
        c["verdict"] = value
    else:
        raise AmrError("kind must be 'status' or 'verdict'")
    c["history"].append({"ts": _now(), "event": f"{kind}={value}", "evidence": evidence,
                         "statement_compared": statement_compared, "rebuilt_by_lead": rebuilt_by_lead})
    _save(path, db)
    log(path, f"{label} {kind} -> {value}. {evidence}".strip())
    return {"label": label, kind: value}


def summary(path: str) -> dict:
    db = _load(path)
    cs = list(db["claims"].values())
    count = lambda key: {k: sum(1 for c in cs if c[key] == k) for k in sorted({str(c[key]) for c in cs})}
    return {
        "title": db["title"], "field": db["field"], "claims": len(cs),
        "by_kind": count("kind"), "by_status": count("status"), "by_verdict": count("verdict"),
        "by_channel": {CHANNELS[k]: sum(1 for c in cs if c["channel"] == k) for k in CHANNELS},
        "frozen": sum(1 for c in cs if c["frozen"]),
        "unfrozen": [c["label"] for c in cs if not c["frozen"] and not c.get("closed")][:50],
        "closed": {c["label"]: c["closed"]["reason"] for c in cs if c.get("closed")},
        "no_verdict_yet": [c["label"] for c in cs if c["verdict"] is None][:50],
        "beyond_full": [c["label"] for c in cs if c["verdict"] in ("PARTIAL", "SPECIALISED", "CONDITIONAL", "NOT-DONE", "REFUTED")][:50],
    }


def _strip_lean(src: str) -> str:
    """Remove comments and string literals so that forbidden words inside them do not count."""
    out, i, n, depth = [], 0, len(src), 0
    while i < n:
        if src.startswith("/-", i):
            depth += 1; i += 2; continue
        if depth and src.startswith("-/", i):
            depth -= 1; i += 2; continue
        if depth:
            i += 1; continue
        if src.startswith("--", i):
            while i < n and src[i] != "\n":
                i += 1
            continue
        if src[i] == '"':
            i += 1
            while i < n and src[i] != '"':
                i += 2 if src[i] == "\\" else 1
            i += 1; out.append('""'); continue
        out.append(src[i]); i += 1
    return "".join(out)


def lean_audit(path: str, label: str, lean_file: str, theorems: list[str] | None = None, compile: bool = False,
               lake_dir: str = "", mem_gb: int = 7, timeout_s: int = 1200) -> dict:
    """Static scan (forbidden constructs, header docstring) and, optionally, a capped compile with #print axioms."""
    db = _load(path)
    c = _claim(db, label)
    f = Path(lean_file).expanduser().resolve()
    if not f.exists():
        raise AmrError(f"no such file {f}")
    src = f.read_text(errors="replace")
    code = _strip_lean(src)
    found = sorted({w for w in FORBIDDEN if re.search(rf"(?<![\w.]){w}(?![\w])", code)})
    header_ok = bool(re.search(r"/-[!\-]", src)) and bool(re.search(r"/-[!\-][\s\S]{40,}?-/", src))
    res = {"label": label, "file": str(f), "sha256": hashlib.sha256(src.encode()).hexdigest()[:16], "ts": _now(),
           "forbidden_found": found, "header_docstring": header_ok, "compiled": False, "axioms": {}, "theorems": theorems or [],
           "compile_output": ""}
    if compile:
        if not lake_dir:
            raise AmrError("compile=True needs lake_dir (the Lean project directory)")
        if not theorems:
            raise AmrError("compile=True needs theorems: the names whose axioms are printed (the main theorems)")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / f.name
            tmp.write_text(src + "\n" + "\n".join(f"#print axioms {t}" for t in theorems) + "\n")
            runner = SKILL.parent.parent / "scripts" / "leanrun.sh"
            env = dict(os.environ, LAKE_DIR=str(Path(lake_dir).expanduser()), LEAN_MEM=f"{mem_gb}G", LEAN_TIMEOUT=str(timeout_s))
            p = subprocess.run(["bash", str(runner), str(tmp)], capture_output=True, text=True, env=env, timeout=timeout_s + 60)
        out = (p.stdout + p.stderr)[-6000:]
        res["compile_output"] = out
        res["compiled"] = p.returncode == 0 and not re.search(r"\berror\b", out)
        for m in re.finditer(r"'([^']+)' depends on axioms: \[([^\]]*)\]", out):
            res["axioms"][m.group(1)] = [a.strip() for a in m.group(2).split(",") if a.strip()]
        for t in theorems:
            if t not in res["axioms"] and re.search(rf"'{re.escape(t)}' does not depend on any axioms", out):
                res["axioms"][t] = []
    axioms_ok = bool(res["axioms"]) and all(set(v) <= ALLOWED_AXIOMS for v in res["axioms"].values()) and \
        all(t in res["axioms"] for t in (theorems or []))
    res["axioms_ok"] = axioms_ok
    res["ok"] = (not found) and header_ok and (res["compiled"] and axioms_ok if compile else False)
    res["static_ok"] = (not found) and header_ok
    audits = _root(path) / ".amr" / "audits"
    (audits / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', label)}.json").write_text(json.dumps(res, indent=1))
    c["lean"] = {"file": str(f), "ok": res["ok"], "compiled": res["compiled"], "static_ok": res["static_ok"],
                 "axioms_ok": axioms_ok, "ts": res["ts"], "sha256": res["sha256"]}
    _save(path, db)
    log(path, f"Lean audit {label}: static_ok={res['static_ok']} compiled={res['compiled']} axioms_ok={axioms_ok} "
              f"forbidden={found or 'none'}")
    return {k: res[k] for k in ("label", "ok", "static_ok", "compiled", "axioms_ok", "forbidden_found", "header_docstring", "axioms")} | {
        "note": "ok=True needs compile=True with a clean compile and only the three standard axioms; "
                "the lead must still rebuild from source and compare the statement before FULL."}


def rules() -> str:
    return (SKILL / "references" / "standing-rules.md").read_text()


def brief(role: str, **params) -> str:
    d = SKILL / "templates" / "briefs"
    roles = sorted(p.stem for p in d.glob("*.md"))
    if role not in roles:
        raise AmrError(f"unknown role {role!r}; available: {roles}")
    params.setdefault("rules", rules())
    for k in ("project", "field", "folder"):
        params.setdefault(k, f"<{k}>")
    return Template((d / f"{role}.md").read_text()).safe_substitute(**params)


def briefs_available() -> list[str]:
    return sorted(p.stem for p in (SKILL / "templates" / "briefs").glob("*.md"))


def _prices() -> dict:
    return json.loads((KIT / "server" / "prices.json").read_text())


def cost(usage: list[dict], prices_file: str = "") -> dict:
    """usage: [{role, tier, input, output, cache_write, cache_read}] (tokens). Returns list-price-equivalent cost."""
    pr = json.loads(Path(prices_file).read_text()) if prices_file else _prices()
    tiers = pr["tiers"]
    by_role: dict[str, float] = {}
    by_tier: dict[str, float] = {}
    comp = {"input": 0.0, "output": 0.0, "cache_write": 0.0, "cache_read": 0.0}
    for u in usage:
        t = u["tier"]
        if t not in tiers:
            raise AmrError(f"unknown tier {t!r}; known: {sorted(tiers)}")
        p = tiers[t]
        parts = {"input": u.get("input", 0) * p["input"], "output": u.get("output", 0) * p["output"],
                 "cache_write": u.get("cache_write", 0) * p["input"] * p.get("cache_write_x", 1.25),
                 "cache_read": u.get("cache_read", 0) * p["cache_read"]}
        parts = {k: v / 1e6 for k, v in parts.items()}
        s = sum(parts.values())
        by_role[u["role"]] = by_role.get(u["role"], 0.0) + s
        by_tier[t] = by_tier.get(t, 0.0) + s
        for k, v in parts.items():
            comp[k] += v
    tot = sum(by_role.values())
    r2 = lambda d: {k: round(v, 2) for k, v in sorted(d.items(), key=lambda kv: -kv[1])}
    return {"total_usd": round(tot, 2), "by_role": r2(by_role), "by_tier": r2(by_tier), "by_component": r2(comp),
            "cache_share": round((comp["cache_write"] + comp["cache_read"]) / tot, 3) if tot else 0.0,
            "price_table": pr.get("note", ""), "caveat": "list-price equivalent, not what was paid"}


def try_cheap_first(p_success: float, cost_cheap: float, cost_strong: float) -> dict:
    """Cheap-first pays iff p_success > r = cost_cheap/cost_strong (expected cost, strong tier as fallback)."""
    if not (0 <= p_success <= 1) or cost_cheap < 0 or cost_strong <= 0:
        raise AmrError("need 0<=p<=1, cost_cheap>=0, cost_strong>0")
    r = cost_cheap / cost_strong
    exp_cheap_first = cost_cheap + (1 - p_success) * cost_strong
    return {"cost_ratio_r": round(r, 4), "break_even_p": round(r, 4), "cheap_first_pays": p_success > r,
            "expected_cost_cheap_first": round(exp_cheap_first, 4), "expected_cost_strong_only": cost_strong,
            "advice": "try the cheap tier first" if p_success > r else "go straight to the strong tier",
            "caveat": "dollars only; hours and owner decisions can dominate when the cheap tier cannot close the residual"}


def paper_boxes(path: str, out: str = "", only_verdicts: list[str] | None = None) -> dict:
    """Render the results appendix: one uniform box per claim (LaTeX, tcolorbox)."""
    db = _load(path)
    esc = lambda s: s  # statements are LaTeX already; context/why are expected to be LaTeX-safe
    org = {"H": "a question stated in the literature", "F": "a question formulated by the project",
           "O": "a question supplied by the owner"}
    parts = [r"% generated by amr_paper_boxes; do not edit by hand",
             r"\newtcolorbox{resultbox}[3]{colback=white,colframe=black!55,fonttitle=\bfseries\small,title={#1\hfill{\small #2 \,|\, #3}},breakable}"]
    n = 0
    for area in sorted({c["area"] for c in db["claims"].values()}):
        parts.append(rf"\subsection{{{area or 'Unclassified'}}}")
        for c in db["claims"].values():
            if c["area"] != area:
                continue
            if only_verdicts and c["verdict"] not in only_verdicts:
                continue
            n += 1
            parts += [rf"\begin{{resultbox}}{{{c['kind'].capitalize()} {n}. {esc(c['title'])}}}{{{c['verdict'] or 'no verdict'}}}{{\texttt{{{c['label']}}}}}",
                      rf"\textbf{{Origin.}} {org[c['channel']]}.\par\smallskip",
                      rf"\textbf{{Context.}} {esc(c['context']) or '(to be written)'}\par\smallskip",
                      rf"\textbf{{Statement.}} {c['statement']}\par\smallskip",
                      rf"\textbf{{Why it matters.}} {esc(c['why']) or '(to be written)'}",
                      r"\end{resultbox}", ""]
    text = "\n".join(parts)
    target = Path(out).expanduser() if out else _root(path) / "paper" / "results_boxes.tex"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    return {"file": str(target), "boxes": n, "missing_context": [c["label"] for c in db["claims"].values() if not c["context"]][:30]}


def anonymity_scan(paper_dir: str, names: list[str], bib_ext: tuple[str, ...] = (".bib", ".bbl")) -> dict:
    """List occurrences of the given source-author names in the paper's text files, outside the reference list."""
    root = _root(paper_dir)
    hits: list[dict] = []
    pats = [(n, re.compile(rf"\b{re.escape(n)}\b", re.I)) for n in names if n.strip()]
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix.lower() in bib_ext or f.suffix.lower() not in (".tex", ".md", ".txt", ".json", ".csv"):
            continue
        if f.name in ("corpus_list.tex",) or ".git" in f.parts:
            continue
        for i, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
            for n, p in pats:
                if p.search(line):
                    hits.append({"file": str(f.relative_to(root)), "line": i, "name": n, "text": line.strip()[:160]})
    return {"clean": not hits, "hits": hits[:200], "n_hits": len(hits),
            "note": "bib/bbl files and corpus_list.tex are exempt (names belong in the reference list only). "
                    "Also check PDF metadata and chat replies."}
