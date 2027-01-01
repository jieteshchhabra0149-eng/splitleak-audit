"""Aggregate normalized duplicate-text and label disagreement audit for CSV splits."""
import argparse
import csv
import itertools
import json
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

SPLITS = ("train", "validation", "test")
MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 100_000
MAX_FIELD = 32_768

class AuditError(ValueError):
    pass

def normalize_text(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())

def audit_csv(path, text_column="text", split_column="split", label_column=None):
    """Return aggregate counts only; no labels, raw texts, identifiers or hashes."""
    required = [text_column, split_column] + ([label_column] if label_column is not None else [])
    if len(set(required)) != len(required):
        raise AuditError("Specify distinct columns.")
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise AuditError("Input must be a regular CSV file no larger than 16 MiB.")
    entries = {split: defaultdict(set) for split in SPLITS}
    counts = dict.fromkeys(SPLITS, 0)
    blanks = dict.fromkeys(SPLITS, 0)
    nonempty = dict.fromkeys(SPLITS, 0)
    label_counts = dict.fromkeys(SPLITS, 0)
    old_limit = csv.field_size_limit(MAX_FIELD)
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader, None)
            if not header or any(not h.strip() or "\x00" in h for h in header) or len(set(header)) != len(header):
                raise AuditError("CSV needs unique nonempty header names.")
            if any(name not in header for name in required):
                raise AuditError("A required column is absent.")
            ti, si = header.index(text_column), header.index(split_column)
            li = header.index(label_column) if label_column is not None else None
            for row_number, row in enumerate(reader, 1):
                if row_number > MAX_ROWS:
                    raise AuditError("CSV exceeds 100,000 data rows.")
                if len(row) != len(header):
                    raise AuditError("CSV contains a row with the wrong field count.")
                if any("\x00" in field for field in row):
                    raise AuditError("CSV contains a NUL character.")
                split = row[si].strip().lower()
                if split == "dev":
                    split = "validation"
                if split not in SPLITS:
                    raise AuditError("Split must be train, validation (or dev), or test.")
                counts[split] += 1
                label = row[li].strip() if li is not None else ""
                if label:
                    label_counts[split] += 1
                key = normalize_text(row[ti])
                if not key:
                    blanks[split] += 1
                    continue
                nonempty[split] += 1
                labels = entries[split][key]
                if label:
                    labels.add(label)
    except (csv.Error, UnicodeError):
        raise AuditError("CSV parsing failed. Use well-formed UTF-8 CSV with bounded fields.") from None
    finally:
        csv.field_size_limit(old_limit)
    summary = {}
    for split in SPLITS:
        summary[split] = {
            "rows": counts[split], "blank_text_rows": blanks[split],
            "nonempty_text_rows": nonempty[split], "unique_normalized_texts": len(entries[split]),
            "repeated_nonempty_rows": nonempty[split] - len(entries[split]),
            "nonblank_label_rows": label_counts[split] if label_column is not None else None,
        }
    pairs = {}
    shared_global, conflicts_global = set(), set()
    for a, b in itertools.combinations(SPLITS, 2):
        shared = entries[a].keys() & entries[b].keys()
        shared_global.update(shared)
        conflicts = {key for key in shared if entries[a][key] and entries[b][key]
                     and len(entries[a][key] | entries[b][key]) > 1}
        conflicts_global.update(conflicts)
        pairs[f"{a}__{b}"] = {
            "shared_unique_texts": len(shared),
            "shared_texts_with_cross_split_label_disagreement": len(conflicts) if label_column is not None else None,
        }
    return {
        "schema_version": 1, "normalization": "NFKC + casefold + whitespace collapse",
        "total_rows": sum(counts.values()), "labels_checked": label_column is not None,
        "splits": summary, "pairs": pairs,
        "unique_texts_shared_across_splits": len(shared_global),
        "unique_shared_texts_with_cross_split_label_disagreement": len(conflicts_global) if label_column is not None else None,
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--text-column", default="text")
    parser.add_argument("--split-column", default="split")
    parser.add_argument("--label-column")
    parser.add_argument("--output", type=Path, help="Create a new JSON report (never overwrite).")
    args = parser.parse_args(argv)
    try:
        report = audit_csv(args.csv, args.text_column, args.split_column, args.label_column)
        payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.output is None:
            print(payload, end="")
        else:
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(payload)
    except (AuditError, OSError) as exc:
        print(f"Audit failed: {exc if isinstance(exc, AuditError) else 'file I/O failed or output already exists.'}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
