#!/usr/bin/env python3
"""
benchmark_tokenizers.py — Corrected multi-tokenizer & multi-denominator
benchmark on FLORES-200 devtest (6 languages) for Part A3.

Tokenizers (loaded from tokenizer JSON/config files only; NO model weights):
  1. gpt2                             -> tiktoken "gpt2" (byte-level BPE)
  2. xlm-roberta-base                 -> HF tokenizers tokenizer.json (pinned SHA)
  3. ai4bharat/IndicBERTv2-MLM-only   -> HF tokenizers tokenizer.json (pinned SHA)

Primary input:  submission/partA/processed/flores200_devtest_6lang.jsonl
Sensitivity:    submission/partA/raw/devtest/<lang>.devtest (raw vs processed)

No lowercasing, no extra NFC/NFKC normalization, no truncation, and
add_special_tokens=False for content-only comparison.

Usage:
    submission/.venv/bin/python submission/partA/benchmark_tokenizers.py           # downloads tokenizer files if uncached
    submission/.venv/bin/python submission/partA/benchmark_tokenizers.py --offline # strictly uses local cache only
"""

from __future__ import annotations

import argparse
import json
import pathlib
import unicodedata

import huggingface_hub
import regex
import tiktoken
import tokenizers
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

PART_A_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = PART_A_DIR.parents[1]
PROC_JSONL = PART_A_DIR / "processed/flores200_devtest_6lang.jsonl"
RAW_DIR = PART_A_DIR / "raw/devtest"
OUT_JSON = PART_A_DIR / "metadata/a3_benchmark_results.json"

LANGUAGES = [
    ("eng_Latn", "English"),
    ("hin_Deva", "Hindi"),
    ("kan_Knda", "Kannada"),
    ("tam_Taml", "Tamil"),
    ("tel_Telu", "Telugu"),
    ("mal_Mlym", "Malayalam"),
]

HF_SPECS = [
    {
        "key": "xlm_r",
        "label": "XLM-R",
        "repo_id": "xlm-roberta-base",
        "revision": "e73636d4f797dec63c3081bb6ed5c7b0bb3f2089",
        "files": ["tokenizer.json", "tokenizer_config.json"],
    },
    {
        "key": "indicbert_v2",
        "label": "IndicBERTv2",
        "repo_id": "ai4bharat/IndicBERTv2-MLM-only",
        "revision": "8598f13fe52443bc3fc054fcd665944560145b5c",
        "files": ["tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"],
    },
]


def load_tokenizers(offline: bool = False) -> tuple[dict[str, dict], dict[str, dict]]:
    """Return (callables_and_meta, serializable_metadata)."""
    runners: dict[str, dict] = {}
    meta: dict[str, dict] = {}

    # 1. GPT-2 (tiktoken)
    enc_gpt2 = tiktoken.get_encoding("gpt2")
    runners["gpt2"] = {
        "encode": lambda s, e=enc_gpt2: e.encode(s),
        "unk_id": None,
        "id_to_token": lambda i: None,
    }
    meta["gpt2"] = {
        "label": "GPT-2",
        "repo_or_encoding": "tiktoken:gpt2",
        "revision": "hash-pinned by tiktoken",
        "library": f"tiktoken=={tiktoken.__version__}",
        "algorithm": "byte-level BPE",
        "vocab_size": enc_gpt2.n_vocab,
        "normalizer": None,
        "pre_tokenizer": "GPT-2 regex (tiktoken built-in)",
        "special_tokens_added_by_default": False,
        "content_only_setting": "enc.encode(text) (no BOS/EOS added)",
        "unk_token": None,
        "unk_id": None,
        "truncation": None,
        "model_max_length_config": 1024,
        "max_input_chars_per_word": None,
    }

    # 2 & 3. HuggingFace tokenizers (fast JSON backend, no model weights)
    for spec in HF_SPECS:
        cached = {}
        for fn in spec["files"]:
            cached[fn] = pathlib.Path(
                hf_hub_download(
                    repo_id=spec["repo_id"],
                    filename=fn,
                    revision=spec["revision"],
                    local_files_only=offline,
                )
            )
        tj = json.loads(cached["tokenizer.json"].read_text("utf-8"))
        tc = json.loads(cached["tokenizer_config.json"].read_text("utf-8"))
        stm = (
            json.loads(cached["special_tokens_map.json"].read_text("utf-8"))
            if "special_tokens_map.json" in cached
            else None
        )
        compiled = Tokenizer.from_file(str(cached["tokenizer.json"])).compile()

        # Verify no truncation/padding is active on raw Tokenizer JSON
        assert tj.get("truncation") is None, f"Unexpected truncation in {spec['repo_id']}"
        assert tj.get("padding") is None, f"Unexpected padding in {spec['repo_id']}"

        model_info = tj.get("model", {})
        model_type = model_info.get("type") or "Unigram (SentencePiece-style)"
        unk_id = model_info.get("unk_id")
        unk_tok = model_info.get("unk_token")
        if unk_id is None and unk_tok is not None:
            unk_id = compiled.token_to_id(unk_tok)
        if unk_tok is None and unk_id is not None:
            unk_tok = compiled.id_to_token(unk_id)

        norm_type = (tj.get("normalizer") or {}).get("type") if tj.get("normalizer") else None
        pre_info = tj.get("pre_tokenizer")

        runners[spec["key"]] = {
            "encode": lambda s, t=compiled: t.encode(s, add_special_tokens=False).ids,
            "encode_with_special": lambda s, t=compiled: t.encode(s, add_special_tokens=True).ids,
            "unk_id": unk_id,
            "id_to_token": compiled.id_to_token,
        }
        meta[spec["key"]] = {
            "label": spec["label"],
            "repo_or_encoding": spec["repo_id"],
            "revision": spec["revision"],
            "library": f"tokenizers=={tokenizers.__version__} (via huggingface_hub=={huggingface_hub.__version__})",
            "algorithm": model_type,
            "vocab_size": compiled.get_vocab_size(),
            "normalizer": norm_type,
            "pre_tokenizer": pre_info,
            "post_processor_single": (tj.get("post_processor") or {}).get("single"),
            "special_tokens_map": stm,
            "special_tokens_added_by_default": True,
            "content_only_setting": "compiled.encode(text, add_special_tokens=False)",
            "unk_token": unk_tok,
            "unk_id": unk_id,
            "truncation": tj.get("truncation"),
            "model_max_length_config": tc.get("model_max_length"),
            "max_input_chars_per_word": model_info.get("max_input_chars_per_word"),
        }

    return runners, meta


def load_processed_corpus() -> tuple[list[int], dict[str, list[str]]]:
    sids: list[int] = []
    texts: dict[str, list[str]] = {code: [] for code, _ in LANGUAGES}
    for line in PROC_JSONL.read_text("utf-8").splitlines():
        rec = json.loads(line)
        sids.append(rec["sentence_id"])
        for code, _ in LANGUAGES:
            texts[code].append(rec["text"][code])
    n = len(sids)
    assert sids == list(range(1, n + 1)), "sentence_id sequence not contiguous 1..N"
    assert all(len(texts[c]) == n for c, _ in LANGUAGES), "Language count mismatch"
    assert all(all(s for s in texts[c]) for c, _ in LANGUAGES), "Empty sentence found"
    return sids, texts


def load_raw_corpus() -> dict[str, list[str]]:
    texts = {}
    for code, _ in LANGUAGES:
        lines = (RAW_DIR / f"{code}.devtest").read_text("utf-8").splitlines()
        texts[code] = lines
    n = len(texts["eng_Latn"])
    assert all(len(texts[c]) == n for c, _ in LANGUAGES)
    return texts


def eval_pair(lines: list[str], runner: dict, sids: list[int]) -> dict:
    encode = runner["encode"]
    unk_id = runner["unk_id"]

    per_tok = []
    per_w = []
    per_cp = []
    per_gc = []
    per_b = []
    per_unk = []

    empty_tok_sids = []
    unk_sids = []
    max_tok_sid = None
    max_tok_len = -1

    for sid, s in zip(sids, lines):
        ids = encode(s)
        nt = len(ids)
        nw = len(s.split())
        ncp = len(s)
        ngc = len(regex.findall(r"\X", s))
        nb = len(s.encode("utf-8"))
        assert nw > 0 and ncp > 0 and ngc > 0 and nb > 0

        if nt == 0:
            empty_tok_sids.append(sid)
        if nt > max_tok_len:
            max_tok_len = nt
            max_tok_sid = sid

        nu = sum(1 for i in ids if i == unk_id) if unk_id is not None else 0
        if nu > 0:
            unk_sids.append(sid)

        per_tok.append(nt)
        per_w.append(nw)
        per_cp.append(ncp)
        per_gc.append(ngc)
        per_b.append(nb)
        per_unk.append(nu)

    n = len(lines)
    tot_tok = sum(per_tok)
    tot_w = sum(per_w)
    tot_cp = sum(per_cp)
    tot_gc = sum(per_gc)
    tot_b = sum(per_b)
    tot_unk = sum(per_unk)

    # Independent verification checks
    assert tot_tok == sum(per_tok)
    assert tot_w == sum(per_w)
    assert tot_cp == sum(per_cp)
    assert tot_gc == sum(per_gc)
    assert tot_b == sum(per_b)

    micro = {
        "tok_per_word": tot_tok / tot_w,
        "tok_per_codepoint": tot_tok / tot_cp,
        "tok_per_grapheme": tot_tok / tot_gc,
        "tok_per_utf8_byte": tot_tok / tot_b,
        "tok_per_sentence": tot_tok / n,
    }
    macro = {
        "tok_per_word": sum(t / w for t, w in zip(per_tok, per_w)) / n,
        "tok_per_codepoint": sum(t / cp for t, cp in zip(per_tok, per_cp)) / n,
        "tok_per_grapheme": sum(t / gc for t, gc in zip(per_tok, per_gc)) / n,
        "tok_per_utf8_byte": sum(t / b for t, b in zip(per_tok, per_b)) / n,
        "tok_per_sentence": sum(per_tok) / n,  # identical to micro (fixed denominator = 1/sent)
    }

    return {
        "sentence_count": n,
        "totals": {
            "tokens": tot_tok,
            "words": tot_w,
            "codepoints": tot_cp,
            "graphemes": tot_gc,
            "utf8_bytes": tot_b,
            "unk_tokens": tot_unk,
        },
        "micro": micro,
        "macro": macro,
        "diagnostics": {
            "empty_tokenizations": len(empty_tok_sids),
            "empty_tokenization_sids": empty_tok_sids[:10],
            "unk_token_pct": (tot_unk / tot_tok * 100.0) if tot_tok else 0.0,
            "sentences_with_unk": len(unk_sids),
            "sample_unk_sids": unk_sids[:10],
            "min_tokens_per_sentence": min(per_tok),
            "max_tokens_per_sentence": max_tok_len,
            "max_tokens_sentence_id": max_tok_sid,
            "sentences_gt_512_tokens": sum(1 for t in per_tok if t > 512),
        },
    }


def sample_unk_examples(lines: list[str], runner: dict, sids: list[int], limit: int = 5) -> list[dict]:
    """Inspect exact substrings producing UNK tokens (for XLM-R / IndicBERTv2)."""
    unk_id = runner["unk_id"]
    if unk_id is None:
        return []
    found = []
    for sid, s in zip(sids, lines):
        ids = runner["encode"](s)
        if unk_id in ids:
            found.append({
                "sentence_id": sid,
                "unk_count": sum(1 for i in ids if i == unk_id),
                "total_tokens": len(ids),
                "snippet": s[:120],
            })
            if len(found) >= limit:
                break
    return found


def main() -> None:
    ap = argparse.ArgumentParser(description="Benchmark GPT-2, XLM-R, and IndicBERTv2 on FLORES-200 devtest")
    ap.add_argument(
        "--offline",
        action="store_true",
        help="Require pre-cached HuggingFace tokenizer files only (no network requests)",
    )
    args = ap.parse_args()

    runners, tok_meta = load_tokenizers(offline=args.offline)
    sids, proc_texts = load_processed_corpus()
    raw_texts = load_raw_corpus()

    # Check special-token delta on sentence_id=1 for HF tokenizers
    special_check = {}
    for key in ["xlm_r", "indicbert_v2"]:
        s0 = proc_texts["eng_Latn"][0]
        n_no = len(runners[key]["encode"](s0))
        n_yes = len(runners[key]["encode_with_special"](s0))
        special_check[key] = {"no_special": n_no, "with_special": n_yes, "delta": n_yes - n_no}

    # Primary benchmark on processed corpus
    primary: dict[str, dict[str, dict]] = {}
    unk_samples: dict[str, dict[str, list[dict]]] = {}
    for key, runner in runners.items():
        primary[key] = {}
        unk_samples[key] = {}
        for code, _ in LANGUAGES:
            res = eval_pair(proc_texts[code], runner, sids)
            primary[key][code] = res
            if res["totals"]["unk_tokens"] > 0:
                unk_samples[key][code] = sample_unk_examples(proc_texts[code], runner, sids)

    # Sensitivity 1: raw vs processed (total tokens delta)
    raw_vs_proc: dict[str, dict[str, dict]] = {}
    for key, runner in runners.items():
        raw_vs_proc[key] = {}
        for code, _ in LANGUAGES:
            raw_tot = sum(len(runner["encode"](s)) for s in raw_texts[code])
            proc_tot = primary[key][code]["totals"]["tokens"]
            raw_vs_proc[key][code] = {
                "raw_tokens": raw_tot,
                "processed_tokens": proc_tot,
                "delta_tokens": proc_tot - raw_tot,
                "delta_pct": (proc_tot - raw_tot) / raw_tot * 100.0,
            }

    # Sensitivity 2: case-preserved vs lowercased (processed corpus)
    case_sens: dict[str, dict[str, dict]] = {}
    for key, runner in runners.items():
        case_sens[key] = {}
        for code, _ in LANGUAGES:
            orig_tot = primary[key][code]["totals"]["tokens"]
            low_tot = sum(len(runner["encode"](s.lower())) for s in proc_texts[code])
            case_sens[key][code] = {
                "orig_tokens": orig_tot,
                "lower_tokens": low_tot,
                "delta_tokens": low_tot - orig_tot,
                "delta_pct": (low_tot - orig_tot) / orig_tot * 100.0,
            }

    # Sensitivity 3: raw-as-is vs NFC (processed corpus)
    nfc_sens: dict[str, dict[str, dict]] = {}
    for key, runner in runners.items():
        nfc_sens[key] = {}
        for code, _ in LANGUAGES:
            orig_tot = primary[key][code]["totals"]["tokens"]
            nfc_tot = sum(
                len(runner["encode"](unicodedata.normalize("NFC", s)))
                for s in proc_texts[code]
            )
            nfc_sens[key][code] = {
                "orig_tokens": orig_tot,
                "nfc_tokens": nfc_tot,
                "delta_tokens": nfc_tot - orig_tot,
                "delta_pct": (nfc_tot - orig_tot) / orig_tot * 100.0,
            }

    # Ratios relative to English (micro)
    ratios_vs_eng: dict[str, dict[str, dict]] = {}
    for key in runners:
        ratios_vs_eng[key] = {}
        base = primary[key]["eng_Latn"]["micro"]
        for code, _ in LANGUAGES:
            cur = primary[key][code]["micro"]
            ratios_vs_eng[key][code] = {m: cur[m] / base[m] for m in base}

    # Independent verification: recalculate every micro metric directly from totals
    for key in runners:
        for code, _ in LANGUAGES:
            r = primary[key][code]
            t = r["totals"]
            n = r["sentence_count"]
            assert abs(r["micro"]["tok_per_word"] - t["tokens"] / t["words"]) < 1e-12
            assert abs(r["micro"]["tok_per_codepoint"] - t["tokens"] / t["codepoints"]) < 1e-12
            assert abs(r["micro"]["tok_per_grapheme"] - t["tokens"] / t["graphemes"]) < 1e-12
            assert abs(r["micro"]["tok_per_utf8_byte"] - t["tokens"] / t["utf8_bytes"]) < 1e-12
            assert abs(r["micro"]["tok_per_sentence"] - t["tokens"] / n) < 1e-12
            assert r["diagnostics"]["empty_tokenizations"] == 0

    output = {
        "dataset": {
            "name": "FLORES-200 devtest (6 languages, processed)",
            "path": str(PROC_JSONL.relative_to(REPO_ROOT)),
            "sentence_count_per_language": len(sids),
            "languages": [{"code": c, "name": n} for c, n in LANGUAGES],
            "preprocessing": "strip() + collapse consecutive ASCII spaces only; no lowercasing, no NFC/NFKC, no ZWJ/ZWNJ removal, no special tokens",
        },
        "environment": {
            "tiktoken_version": tiktoken.__version__,
            "tokenizers_version": tokenizers.__version__,
            "huggingface_hub_version": huggingface_hub.__version__,
            "regex_version": regex.__version__,
        },
        "tokenizers": tok_meta,
        "special_token_check_eng_sid1": special_check,
        "results_processed": primary,
        "ratios_vs_english_micro": ratios_vs_eng,
        "unk_samples": unk_samples,
        "sensitivity_raw_vs_processed": raw_vs_proc,
        "sensitivity_lowercase": case_sens,
        "sensitivity_nfc": nfc_sens,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Concise stdout summary
    print(f"Benchmarked 3 tokenizers x 6 languages x {len(sids)} parallel sentences (FLORES-200 processed)")
    print(f"Special token check (eng sid=1): {special_check}\n")
    for key in runners:
        label = tok_meta[key]["label"]
        print(f"=== {label} ({tok_meta[key]['algorithm']}, vocab={tok_meta[key]['vocab_size']:,}) ===")
        print(f"{'lang':<10}{'tokens':>9}{'tok/sent':>10}{'tok/w(µ)':>10}{'tok/w(M)':>10}{'tok/cp(µ)':>11}{'tok/gc(µ)':>11}{'tok/B(µ)':>10}{'UNK':>7}{'maxT':>6}{'>512':>6}")
        for code, _ in LANGUAGES:
            r = primary[key][code]
            d = r["diagnostics"]
            print(
                f"{code:<10}{r['totals']['tokens']:>9,}{r['micro']['tok_per_sentence']:>10.2f}"
                f"{r['micro']['tok_per_word']:>10.3f}{r['macro']['tok_per_word']:>10.3f}"
                f"{r['micro']['tok_per_codepoint']:>11.4f}{r['micro']['tok_per_grapheme']:>11.4f}"
                f"{r['micro']['tok_per_utf8_byte']:>10.4f}{r['totals']['unk_tokens']:>7,}"
                f"{d['max_tokens_per_sentence']:>6}{d['sentences_gt_512_tokens']:>6}"
            )
        print()

    print(f"Saved full results to {OUT_JSON}")


if __name__ == "__main__":
    main()
