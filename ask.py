"""Send one question file to a running AXIOM server and print answer + timing.

Usage: python ask.py question.txt [http://localhost:9006]
The file must be UTF-8 in the BTC format (Câu hỏi: ... / Đáp án: / A. ... D.).
"""
import json
import sys
import time
import urllib.error
import urllib.request

path = sys.argv[1]
base = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:9006"
body = open(path, encoding="utf-8").read().encode("utf-8")
req = urllib.request.Request(
    base + "/answer",
    data=body,
    headers={"X-Axiom": "1", "Content-Type": "text/plain; charset=utf-8"},
    method="POST",
)
start = time.monotonic()
try:
    with urllib.request.urlopen(req, timeout=90) as res:
        row = json.load(res)
except urllib.error.HTTPError as exc:
    row = json.load(exc)
wall = time.monotonic() - start
sys.stdout.reconfigure(encoding="utf-8")
print(f"status={row['status']} answer={row['answer']!r} error={row['error']!r}")
print(f"sources={len(row['sources'])} server={row['elapsed_ms'] / 1000:.2f}s total={wall:.2f}s")
