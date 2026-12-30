# SplitLeak Audit: local-browser edition

AI-assisted educational ML evaluation audit prepared for Jietesh Chhabra. This is an independent educational project, not an accepted upstream contribution. The original Python reference audit is included. This edition eliminates the Python server and file upload path: the CSV is read in the browser and transferred to a dedicated Web Worker for processing. It uses no external runtime, analytics, cloud inference, API or persistent storage. The downloadable JSON contains aggregate counts only. JavaScript can be inspected locally. A browser or extensions outside this application are outside its privacy guarantees.

## Run it

Extract this ZIP and open a terminal in the extracted directory. With Python 3 installed, run:

```
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open http://127.0.0.1:8000/ in a browser. The static app requires a Web Worker and will not work directly as a `file://` URL. Click **Try fictional example**, or select a UTF-8 CSV from your own device, enter the exact column names and click **Run audit**. Leave the optional label column empty for unlabeled rows. Reset clears the displayed results; changing the file or options clears them and stops the current work. No changes are made to the input file. Use Download JSON to save the aggregate report. Cancel terminates its worker; JavaScript memory is garbage collected, not guaranteed securely erased.

## Results

The included fictional 12-row fixture produces 3 unique texts shared across splits and 2 with cross-split label disagreements. Pairwise overlaps are 2 (train/validation), 3 (train/test), 2 (validation/test). These are audit signals, not proof of intentional leakage, and the global unique count is not the sum of pairs. Repetition within a split is counted separately. No detection of paraphrases, near duplicates, shared entities, temporal leakage, or pretrained model contamination. Never infer production model quality from this fixture.

Matching uses Unicode NFKC, a complete casefold mapping generated from Python 3.12's Unicode 15.0.0 database (1,530 non-identity mappings), and Python-style whitespace collapse. Native JavaScript NFKC depends on the browser Unicode version, so future/new Unicode characters may differ from the Python reference; parity is confirmed only for the tested cases. The parser is intentionally stricter about NUL in headers, uses fatal UTF-8 decoding, supports BOM, CR/LF, quoted fields and escaped doubled quotes, and limits 16 MiB, 100,000 rows, and 32,768 Unicode code points per field. For exact Python normalization behavior use the unchanged offline Python engine under reference/. The generated casefold map is derived from the Unicode character database supplied with Python; the C/F mappings were independently verified against the official Unicode 15.0.0 CaseFolding.txt file. Original code is MIT; the Unicode data notice is preserved in UNICODE-LICENSE.txt.

## Tests and evidence

`python tests/parity.py` (Python 3.12 + Node 24, both standard libraries only). 13 test groups cover the original example, unlabeled/custom columns, BOM, multiline quoted fields, Unicode/casefold, adversarial property names, malformed and oversized data, exact emoji field cap, and 40 deterministic randomized synthetic CSVs. Valid reports are compared to the original Python audit, invalid fixtures fail closed. See tests/parity.log. The browser audit used a local static preview only: fictional example, real local CSV picker, downloaded JSON equality with frozen original Python output, reset, and missing-file message. See tests/browser_export.json and EVIDENCE.md. No physical mobile test or formal security review. The entire app is static and needs no paid compute.

The GitHub Actions parity workflow runs this same standard-library-only test command on Ubuntu with Python 3.12 and Node.js 24 for main and portfolio branch pushes, PRs targeting main, and manual runs. It checks out the tested revision with read-only permissions and does not install application dependencies. It does not replace rendered-browser or production validation.

Learning exercise: run the example, explain why pair counts exceed the global count and how label disagreements are determined. The original reference engine is preserved without modifications. Unicode data attribution: https://www.unicode.org/license.txt and https://www.unicode.org/versions/Unicode15.0.0/ .
