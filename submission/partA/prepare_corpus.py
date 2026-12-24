#!/usr/bin/env python3
"""
prepare_corpus.py — Reproducible FLORES-200 devtest extraction, alignment
verification, quality audit, and minimal whitespace preprocessing for Part A1.

Does NOT modify raw files, does NOT lowercase, does NOT apply Unicode
normalization (NFC/NFKC), does NOT strip ZWJ/ZWNJ, and does NOT run any
tokenizer or fertility calculation.

Usage:
    submission/.venv/bin/python submission/partA/prepare_corpus.py
    submission/.venv/bin/python submission/partA/prepare_corpus.py --extract
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import re
import tarfile
import unicodedata

PART_A_DIR = pathlib.Path(__file__).resolve().parent
RAW_DIR = PART_A_DIR / "raw"
PROCESSED_DIR = PART_A_DIR / "processed"
META_DIR = PART_A_DIR / "metadata"
TARBALL_PATH = RAW_DIR / "flores200_dataset.tar.gz"
EXPECTED_TARBALL_SHA256 = (
    "b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6"
)

LANGUAGES = [
    ("eng_Latn", "English", (0x0041, 0x024F)),
    ("hin_Deva", "Hindi", (0x0900, 0x097F)),
    ("kan_Knda", "Kannada", (0x0C80, 0x0CFF)),
    ("tam_Taml", "Tamil", (0x0B80, 0x0BFF)),
    ("tel_Telu", "Telugu", (0x0C00, 0x0C7F)),
    ("mal_Mlym", "Malayalam", (0x0D00, 0x0D7F)),
]

TAR_MEMBERS = [
    "./flores200_dataset/README",
    "./flores200_dataset/metadata_devtest.tsv",
] + [f"./flores200_dataset/devtest/{code}.devtest" for code, _, _ in LANGUAGES]


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_raw(overwrite: bool = False) -> None:
    if not TARBALL_PATH.exists():
        raise FileNotFoundError(
            f"Missing archive: {TARBALL_PATH}. Download from "
            "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz"
        )
    digest = sha256_file(TARBALL_PATH)
    if digest != EXPECTED_TARBALL_SHA256:
        raise ValueError(
            f"Tarball SHA-256 mismatch: got {digest}, expected {EXPECTED_TARBALL_SHA256}"
        )
    with tarfile.open(TARBALL_PATH, "r:gz") as tf:
        available = set(tf.getnames())
        for member_name in TAR_MEMBERS:
            if member_name not in available:
                raise KeyError(f"Expected member missing from tarball: {member_name}")
            rel = pathlib.Path(member_name).relative_to("./flores200_dataset")
            dest = RAW_DIR / rel
            if dest.exists() and not overwrite:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(member_name)
            if src is None:
                raise RuntimeError(f"Could not extract {member_name}")
            dest.write_bytes(src.read())


def inspect_lines(
    lines: list[str], script_range: tuple[int, int], file_bytes: int | None = None
) -> dict:
    n = len(lines)
    lo, hi = script_range
    total_chars = sum(len(l) for l in lines)
    total_utf8_bytes = sum(len(l.encode("utf-8")) for l in lines)
    counts = collections.Counter(lines)
    dups = {k: v for k, v in counts.items() if v > 1}

    return {
        "sentence_count": n,
        "file_bytes": file_bytes,
        "total_chars": total_chars,
        "mean_chars_per_sentence": round(total_chars / n, 2),
        "total_utf8_bytes_no_newlines": total_utf8_bytes,
        "mean_utf8_bytes_per_sentence": round(total_utf8_bytes / n, 2),
        "utf8_bytes_per_char": round(total_utf8_bytes / total_chars, 4),
        "empty_or_whitespace_only": sum(1 for l in lines if not l.strip()),
        "duplicate_unique_strings": len(dups),
        "duplicate_extra_rows": sum(v - 1 for v in dups.values()),
        "leading_or_trailing_whitespace_lines": sum(1 for l in lines if l != l.strip()),
        "repeated_ascii_space_lines": sum(1 for l in lines if re.search(r" {2,}", l)),
        "tab_lines": sum(1 for l in lines if "\t" in l),
        "nbsp_lines": sum(1 for l in lines if "\u00a0" in l),
        "not_nfc_lines": sum(1 for l in lines if l != unicodedata.normalize("NFC", l)),
        "not_nfkc_lines": sum(1 for l in lines if l != unicodedata.normalize("NFKC", l)),
        "not_nfd_lines": sum(1 for l in lines if l != unicodedata.normalize("NFD", l)),
        "replacement_char_u_fffd_lines": sum(1 for l in lines if "\ufffd" in l),
        "bom_u_feff_lines": sum(1 for l in lines if "\ufeff" in l),
        "control_char_cc_lines": sum(
            1 for l in lines if any(unicodedata.category(c) == "Cc" for c in l)
        ),
        "html_tag_like_lines": sum(
            1 for l in lines if re.search(r"<[a-zA-Z/][^>]*>", l)
        ),
        "html_entity_like_lines": sum(
            1 for l in lines if re.search(r"&[a-zA-Z]+;|&#\d+;", l)
        ),
        "triple_quote_lines": sum(1 for l in lines if '"""' in l),
        "zwj_count": sum(l.count("\u200d") for l in lines),
        "zwj_lines": sum(1 for l in lines if "\u200d" in l),
        "zwnj_count": sum(l.count("\u200c") for l in lines),
        "zwnj_lines": sum(1 for l in lines if "\u200c" in l),
        "target_script_codepoints": sum(
            1 for l in lines for c in l if lo <= ord(c) <= hi
        ),
        "ascii_alpha_codepoints": sum(
            1 for l in lines for c in l if c.isascii() and c.isalpha()
        ),
    }


def preprocess_line(line: str) -> str:
    """
    Minimal, reversible whitespace cleanup ONLY:
      1. Strip leading/trailing whitespace.
      2. Collapse repeated consecutive ASCII spaces ('  '+ -> ' ').
    Preserves casing, Unicode code-point sequences (no NFC/NFKC), ZWJ/ZWNJ,
    and punctuation/quotes verbatim.
    """
    return re.sub(r" +", " ", line.strip())


def main() -> None:
    ap = argparse.ArgumentParser(description="Prepare FLORES-200 devtest 6-lang corpus")
    ap.add_argument(
        "--extract",
        action="store_true",
        help="Extract the 6 devtest files, README, and metadata_devtest.tsv from raw tarball",
    )
    ap.add_argument(
        "--overwrite-raw",
        action="store_true",
        help="Allow overwriting already-extracted raw files during --extract",
    )
    args = ap.parse_args()

    if args.extract:
        extract_raw(overwrite=args.overwrite_raw)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    meta_path = RAW_DIR / "metadata_devtest.tsv"
    if not meta_path.exists():
        raise FileNotFoundError(
            f"Missing {meta_path}. Re-run with --extract."
        )

    meta_lines = meta_path.read_text("utf-8").splitlines()
    header = meta_lines[0].split("\t")
    meta_rows = [dict(zip(header, row.split("\t"))) for row in meta_lines[1:]]
    n_meta = len(meta_rows)

    raw_texts: dict[str, list[str]] = {}
    proc_texts: dict[str, list[str]] = {}
    raw_stats: dict[str, dict] = {}
    proc_stats: dict[str, dict] = {}
    modified_counts: dict[str, int] = {}
    checksums: dict[str, str] = {}

    if TARBALL_PATH.exists():
        checksums["raw/flores200_dataset.tar.gz"] = sha256_file(TARBALL_PATH)
    checksums["raw/README"] = sha256_file(RAW_DIR / "README")
    checksums["raw/metadata_devtest.tsv"] = sha256_file(meta_path)

    for code, name, srange in LANGUAGES:
        raw_path = RAW_DIR / "devtest" / f"{code}.devtest"
        raw_bytes = raw_path.read_bytes()
        assert b"\r\n" not in raw_bytes, f"Unexpected CRLF in {raw_path}"
        lines = raw_bytes.decode("utf-8").splitlines()
        assert len(lines) == n_meta, (
            f"Alignment mismatch for {code}: {len(lines)} lines vs {n_meta} metadata rows"
        )
        raw_texts[code] = lines
        raw_stats[code] = inspect_lines(lines, srange, file_bytes=len(raw_bytes))
        checksums[f"raw/devtest/{code}.devtest"] = sha256_file(raw_path)

        cleaned = [preprocess_line(l) for l in lines]
        assert len(cleaned) == n_meta
        assert all(cleaned), f"Empty line created during preprocessing for {code}"
        proc_texts[code] = cleaned
        modified_counts[code] = sum(1 for a, b in zip(lines, cleaned) if a != b)

        out_path = PROCESSED_DIR / f"{code}.txt"
        out_path.write_text("\n".join(cleaned) + "\n", encoding="utf-8")
        proc_stats[code] = inspect_lines(
            cleaned, srange, file_bytes=out_path.stat().st_size
        )
        checksums[f"processed/{code}.txt"] = sha256_file(out_path)

    jsonl_path = PROCESSED_DIR / "flores200_devtest_6lang.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as f:
        for idx in range(n_meta):
            record = {
                "sentence_id": idx + 1,  # 1-based positional ID matching metadata_devtest.tsv
                "domain": meta_rows[idx]["domain"],
                "topic": meta_rows[idx]["topic"],
                "url": meta_rows[idx]["URL"],
                "has_image": meta_rows[idx]["has_image"],
                "has_hyperlink": meta_rows[idx]["has_hyperlink"],
                "text": {code: proc_texts[code][idx] for code, _, _ in LANGUAGES},
                "is_nfc_raw": {
                    code: raw_texts[code][idx]
                    == unicodedata.normalize("NFC", raw_texts[code][idx])
                    for code, _, _ in LANGUAGES
                },
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    checksums["processed/flores200_devtest_6lang.jsonl"] = sha256_file(jsonl_path)

    # Check processed JSONL alignment invariant
    jsonl_lines = jsonl_path.read_text("utf-8").splitlines()
    assert len(jsonl_lines) == n_meta
    for i, jl in enumerate(jsonl_lines, 1):
        rec = json.loads(jl)
        assert rec["sentence_id"] == i
        assert set(rec["text"].keys()) == {code for code, _, _ in LANGUAGES}

    report = {
        "dataset": "FLORES-200",
        "split": "devtest",
        "source_url": "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz",
        "expected_tarball_sha256": EXPECTED_TARBALL_SHA256,
        "alignment_method": (
            "Positional 1-based sentence_id aligned to metadata_devtest.tsv "
            "per FLORES-200 README (no explicit sentence_id column in raw archive); "
            "verified equal line counts across all 6 languages + metadata and spot-checked semantically."
        ),
        "metadata_summary": {
            "rows": n_meta,
            "columns": header,
            "unique_urls": len({r["URL"] for r in meta_rows}),
            "domains": dict(collections.Counter(r["domain"] for r in meta_rows)),
            "has_image": dict(collections.Counter(r["has_image"] for r in meta_rows)),
            "has_hyperlink": dict(collections.Counter(r["has_hyperlink"] for r in meta_rows)),
        },
        "preprocessing": {
            "applied": [
                "strip leading/trailing whitespace per sentence",
                "collapse consecutive ASCII spaces ('  '+ -> ' ')",
            ],
            "not_applied": [
                "lowercasing",
                "Unicode normalization (NFC/NFKC/NFD)",
                "ZWJ/ZWNJ removal",
                "quote/punctuation normalization",
                "sentence filtering or deduplication",
            ],
            "lines_modified_per_language": modified_counts,
        },
        "languages": {
            code: {
                "name": name,
                "raw": raw_stats[code],
                "processed": proc_stats[code],
            }
            for code, name, _ in LANGUAGES
        },
    }

    report_path = META_DIR / "quality_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    csum_path = META_DIR / "checksums.sha256"
    csum_lines = [f"{digest}  {rel}" for rel, digest in sorted(checksums.items())]
    csum_path.write_text("\n".join(csum_lines) + "\n", encoding="utf-8")

    print(f"FLORES-200 devtest 6-lang corpus verified: {n_meta} aligned sentences per language")
    print(f"{'code':<10}{'lang':<10}{'chars(raw)':>12}{'bytes(raw)':>12}{'multi_sp':>10}{'lead/tr':>9}{'not_nfc':>9}{'mod_proc':>10}")
    print("-" * 82)
    for code, name, _ in LANGUAGES:
        r = raw_stats[code]
        print(
            f"{code:<10}{name:<10}{r['total_chars']:>12,}{r['total_utf8_bytes_no_newlines']:>12,}"
            f"{r['repeated_ascii_space_lines']:>10}{r['leading_or_trailing_whitespace_lines']:>9}"
            f"{r['not_nfc_lines']:>9}{modified_counts[code]:>10}"
        )
    print(f"\nWrote:\n  {PROCESSED_DIR}\n  {report_path}\n  {csum_path}")


if __name__ == "__main__":
    main()
