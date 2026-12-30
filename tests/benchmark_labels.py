"""Compare a saved baseline engine.js with the current candidate (Node 24)."""
import csv
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER = """
const fs=require('node:fs');
const {performance}=require('node:perf_hooks');
global.self=globalThis;
require(process.argv[1]);
require(process.argv[2]);
const bytes=fs.readFileSync(process.argv[3]);
const start=performance.now();
const report=SplitLeak.auditBytes(new Uint8Array(bytes),'text','split',process.argv[4]==='label'?'label':null);
console.log(JSON.stringify({ms:performance.now()-start,rssKiB:process.resourceUsage().maxRSS,report}));
"""

def main():
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python tests/benchmark_labels.py /path/to/baseline-engine.js")
    engines={"baseline":Path(sys.argv[1]).resolve(),"candidate":ROOT/"dist/engine.js"}
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("unique","high_cardinality"):
            p=Path(tmp)/f"{name}.csv"
            with p.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(["text","split","label"])
                for i in range(100000):
                    w.writerow([f"item {i%50000}" if name=="unique" else "same text",
                                "train" if i<50000 else "test",f"label-{i}"])
            for mode in (("label","none") if name=="unique" else ("label",)):
                results={}
                for tag,engine in engines.items():
                    runs=[json.loads(subprocess.check_output(
                        ["node","-e",WORKER,str(ROOT/"dist/casefold.js"),str(engine),str(p),mode],
                        text=True)) for _ in range(3)]
                    assert all(r["report"]==runs[0]["report"] for r in runs)
                    results[tag]=runs
                assert results["baseline"][0]["report"]==results["candidate"][0]["report"]
                print(name,mode,json.dumps({tag:{"median_ms":round(statistics.median(r["ms"] for r in runs),2),
                    "median_rss_kib":statistics.median(r["rssKiB"] for r in runs),
                    "rss_samples":[r["rssKiB"] for r in runs]} for tag,runs in results.items()}))

if __name__=="__main__":main()
