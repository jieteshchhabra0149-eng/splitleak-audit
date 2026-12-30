# Bounded label state: review candidate

AI-assisted change; no change to the original Python reference, frozen example, model metrics, report schema, parser or UI. An empty label state needs no label value. A single nonblank label retains just one representative; two different labels replace it with an internal symbol. For any shared key, both split states must be nonempty and their union must have at least two distinct labels. This is equivalent to the old set-union test, including multiple distinct labels in a single split when the other split has a nonblank label.

## Verification

Python 3.12.16 / Node 24.24.0 on a Linux CPU, `python tests/parity.py`: 15/15 test groups passed (18.294 s), including 729 combinations of label states across three splits, unlabeled comparison, and 100,000 rows with distinct labels on one text. Existing randomized and malformed-input cases remain. Reports match the unchanged Python reference.

The following original-vs-candidate results used three fresh Node processes per fixture and engine, on 100,000 synthetic rows. All result objects were equal. Process maximum RSS is a whole-process measurement; not browser heap or a device guarantee. Timing varies with host load. The labeled unique-key case ran slower in this sample, so the improvement is memory usage only.

| Fixture | Baseline median peak RSS (KiB) | Candidate | Baseline median audit ms | Candidate |
| --- | ---: | ---: | ---: | ---: |
| 50,000 shared text keys, labels checked | 150376 | 86428 | 1227.09 | 1579.88 |
| 50,000 shared text keys, no label checking | 128040 | 80788 | 1283.33 | 876.90 |
| One text with 100,000 distinct labels | 81536 | 55908 | 790.21 | 704.47 |

Reproduce from this branch by saving the original engine: `git show 25f2ffbc22254339b9d5c8a32e4e9d104706fc86:dist/engine.js > /tmp/old-engine.js`, then `python tests/benchmark_labels.py /tmp/old-engine.js`. No live browser memory profiling, physical mobile test or new Hugging Face deployment was performed.

A second run using the checked-in benchmark script independently confirmed equal JSON reports. Peak RSS medians (baseline → candidate): 150720 → 86236 KiB, 128092 → 80860 KiB, 82248 → 56116 KiB, respectively. Audit time medians were 1454.90 → 1053.06 ms, 947.27 → 933.72 ms, 895.87 → 782.87 ms. The first fixture had the opposite timing direction in the initial run; no stable speedup claim. Memory reductions were 42.8%, 36.9%, and 31.8% on this repeat.
