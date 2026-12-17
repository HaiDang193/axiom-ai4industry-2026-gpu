"""Run every question listed in answers.json (next to this script) against an AXIOM server.

Usage: python run_set.py LABEL [http://localhost:9006] [think=0|think=1]
Writes results-LABEL.csv next to this script and prints a summary.
Expected answers come from answers.json (drafted, check them against the book).
"""
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

here = Path(__file__).parent
label = sys.argv[1]
base = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:9006"
query = ("?" + sys.argv[3]) if len(sys.argv) > 3 else ""
key = json.loads((here / "answers.json").read_text(encoding="utf-8"))
sys.stdout.reconfigure(encoding="utf-8")

rows = []
for name, expected in key.items():
    body = (here / name).read_text(encoding="utf-8").encode("utf-8")
    req = urllib.request.Request(base + "/answer" + query, data=body, method="POST",
        headers={"X-Axiom": "1", "Content-Type": "text/plain; charset=utf-8"})
    start = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=90) as res:
            row = json.load(res)
    except urllib.error.HTTPError as exc:
        row = json.load(exc)
    wall = time.monotonic() - start
    ok = row["status"] == "OK" and row["answer"] == expected
    thinking = row.get("thinking") or {}
    rows.append({"question": name, "expected": expected, "answer": row["answer"], "status": row["status"],
                 "error": row["error"], "correct": ok, "sources": len(row["sources"]),
                 "think_used": thinking.get("used", False), "think_tokens": thinking.get("think_tokens", 0),
                 "think_forced": thinking.get("forced", False),
                 "server_s": round(row["elapsed_ms"] / 1000, 2), "total_s": round(wall, 2)})
    note = f"nghĩ {thinking['think_tokens']} tok" + (" (cắt)" if thinking.get("forced") else "") if thinking.get("used") else ""
    print(f"{name}  {'ĐÚNG' if ok else 'SAI '}  trả lời={row['answer'] or row['error']!r:12} đáp án={expected!r:10} {wall:6.2f}s {note}")

with open(here / f"results-{label}.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
times = sorted(r["total_s"] for r in rows)
print(f"\n[{label}] đúng {sum(r['correct'] for r in rows)}/{len(rows)} | "
      f"trung bình {sum(times) / len(times):.2f}s | chậm nhất {times[-1]:.2f}s | "
      f"lỗi/không trả lời {sum(r['status'] != 'OK' for r in rows)}")
