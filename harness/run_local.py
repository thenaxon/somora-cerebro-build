#!/usr/bin/env python3
"""One-shot run of a local model through LiteLLM (streaming, no tools).

Saves everything incrementally so nothing is lost:
  reasoning.txt, answer.txt (raw streamed), index.html (extracted), meta.json, stream.log

python3 harness/run_local.py <run_dir> <model> [--effort high] [--thinking 65536] [--max-tokens 196608]
"""
import argparse
import json
import os
import re
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ap = argparse.ArgumentParser()
ap.add_argument("run_dir")
ap.add_argument("model")
ap.add_argument("--effort", default=None)
ap.add_argument("--thinking", type=int, default=None)
ap.add_argument("--max-tokens", type=int, default=262144)
ap.add_argument("--kwargs", default=None, help="chat_template_kwargs as JSON")
ap.add_argument("--base", default=os.environ.get("EXPERIMENT_BASE_URL"),
                help="OpenAI-compatible base URL, such as https://engine.example/v1 (or EXPERIMENT_BASE_URL)")
a = ap.parse_args()
if not a.base:
    ap.error("set --base or EXPERIMENT_BASE_URL")
base = a.base.rstrip("/")
key = os.environ.get("EXPERIMENT_API_KEY")

out = Path(a.run_dir)
out.mkdir(parents=True, exist_ok=True)
prompt = (ROOT / "prompt" / "PROMPT.md").read_text()
(out / "PROMPT.md").write_text(prompt)

body = {"model": a.model, "messages": [{"role": "user", "content": prompt}], "stream": True,
        "stream_options": {"include_usage": True}, "max_tokens": a.max_tokens}
if a.effort:
    body["reasoning_effort"] = a.effort
if a.thinking:
    body["thinking_token_budget"] = a.thinking
if a.kwargs:
    body["chat_template_kwargs"] = json.loads(a.kwargs)

meta = {"model": a.model, "endpoint": base, "mode": "one-shot chat completion, streaming, no tools",
        "params": {k: v for k, v in body.items() if k not in ("messages", "stream", "stream_options")},
        "started": datetime.now().astimezone().isoformat(timespec="seconds")}
(out / "meta.json").write_text(json.dumps(meta, indent=1))

headers = {"Content-Type": "application/json"}
if key:
    headers["Authorization"] = "Bearer " + key
req = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(), headers=headers)
t0 = time.time()
first = None
finish = None
usage = None
served_model = None
rf = open(out / "reasoning.txt", "w")
af = open(out / "answer.txt", "w")
log = open(out / "stream.log", "w")
err = None
try:
    with urllib.request.urlopen(req, timeout=4 * 3600) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                ev = json.loads(data)
            except Exception:
                log.write(line + "\n")
                continue
            served_model = ev.get("model") or served_model
            if ev.get("usage"):
                usage = ev["usage"]
            for ch in ev.get("choices") or []:
                d = ch.get("delta") or {}
                rs = d.get("reasoning_content") or d.get("reasoning")
                if rs:
                    rf.write(rs); rf.flush()
                if d.get("content"):
                    if first is None:
                        first = time.time() - t0
                    af.write(d["content"]); af.flush()
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
except Exception as e:  # keep partial output
    err = repr(e)
finally:
    rf.close(); af.close(); log.close()

ans = (out / "answer.txt").read_text()
docs = re.findall(r"<!doctype html.*?</html>", ans, re.S | re.I)
html_ok = bool(docs)
(out / "index.html").write_text(docs[-1] if docs else ans)
meta.update({"ended": datetime.now().astimezone().isoformat(timespec="seconds"),
             "duration_s": round(time.time() - t0, 1), "time_to_first_answer_token_s": first and round(first, 1),
             "finish_reason": finish, "usage": usage, "served_model": served_model, "error": err,
             "complete_html": html_ok, "html_documents_in_answer": len(docs), "answer_chars": len(ans),
             "reasoning_chars": (out / "reasoning.txt").stat().st_size})
(out / "meta.json").write_text(json.dumps(meta, indent=1))
print(json.dumps({k: meta[k] for k in ("model", "duration_s", "finish_reason", "complete_html", "error", "usage")}))
