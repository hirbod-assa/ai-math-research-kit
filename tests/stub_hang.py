#!/usr/bin/env python3
"""Stub worker that answers as a stream-json result event and then leaves a child process holding stdout open (the pilot's hang)."""
import json, subprocess, sys
sys.stdin.read()
rep = {"conclusion": "novel", "corpus_queries": ["unimodal marginals bound"], "web_queries": ["worst case sum"], "web_hits": [], "notes": "stub"}
print(json.dumps({"type": "result", "result": "done\n```json\n" + json.dumps(rep) + "\n```", "total_cost_usd": 0.01}), flush=True)
subprocess.Popen(["sleep", "600"])          # inherits stdout: keeps the pipe open
