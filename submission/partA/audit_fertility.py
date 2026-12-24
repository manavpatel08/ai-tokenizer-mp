#!/usr/bin/env python3
"""
audit_fertility.py — Isolated evidence-rule audit harness for starter_kit/fertility.py (Part A2).

Uses ONLY GPT-2 (tiktoken) and Python stdlib + regex (already installed as a tiktoken
dependency) to test one isolated variable at a time without modifying starter_kit/.
Does NOT perform the Part A3 multilingual tokenizer comparison.

Usage:
    submission/.venv/bin/python submission/partA/audit_fertility.py
"""

from __future__ import annotations

import json
import pathlib
import unicodedata

import regex
import tiktoken

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLE_ENG = REPO_ROOT / "starter_kit/corpus_sample/eng_sample.txt"
SAMPLE_HIN = REPO_ROOT / "starter_kit/corpus_sample/hin_sample.txt"
FLORES_RAW_DIR = REPO_ROOT / "submission/partA/raw/devtest"
FLORES_LANGS = ["eng_Latn", "hin_Deva", "kan_Knda", "tam_Taml", "tel_Telu", "mal_Mlym"]
OUT_JSON = pathlib.Path(__file__).resolve().parent / "metadata/a2_audit_results.json"


def read_lines_orig(path: pathlib.Path, nfc: bool = True) -> list[str]:
    lines = []
    with path.open("r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if nfc:
                line = unicodedata.normalize("NFC", line)
            lines.append(line)
    return lines


def grapheme_count(text: str) -> int:
    # Unicode Extended Grapheme Clusters (\X) via the `regex` module.
    return len(regex.findall(r"\X", text))


def compute_metrics(
    lines: list[str],
    encode,
    *,
    lowercase: bool = True,
    split_mode: str = "single_space",  # "single_space" or "whitespace"
) -> dict:
    per_line_fert = []
    per_line_tpc = []
    tot_tok = 0
    tot_word = 0
    tot_cp = 0
    tot_gc = 0
    tot_bytes = 0
    for raw_line in lines:
        line = raw_line.lower() if lowercase else raw_line
        toks = encode(line)
        words = line.split(" ") if split_mode == "single_space" else line.split()
        nt, nw = len(toks), len(words)
        ncp = len(line)
        ngc = grapheme_count(line)
        nb = len(line.encode("utf-8"))
        per_line_fert.append(nt / nw)
        per_line_tpc.append(nt / ncp)
        tot_tok += nt
        tot_word += nw
        tot_cp += ncp
        tot_gc += ngc
        tot_bytes += nb
    n = len(lines)
    return {
        "n_lines": n,
        "total_tokens": tot_tok,
        "total_words": tot_word,
        "total_codepoints": tot_cp,
        "total_graphemes": tot_gc,
        "total_utf8_bytes": tot_bytes,
        "macro_tok_per_word": sum(per_line_fert) / n,
        "micro_tok_per_word": tot_tok / tot_word,
        "macro_tok_per_codepoint": sum(per_line_tpc) / n,
        "micro_tok_per_codepoint": tot_tok / tot_cp,
        "micro_tok_per_grapheme": tot_tok / tot_gc,
        "micro_tok_per_utf8_byte": tot_tok / tot_bytes,
    }


def test_a_whitespace(enc) -> dict:
    print("\n=== TEST A: Repeated whitespace & word counting ===")
    controlled = [
        ("one_space", "the cat sat"),
        ("two_spaces", "the cat  sat"),
        ("multiple_spaces", "the   cat    sat"),
        ("lead_trail_spaces", "  the cat sat  "),
        ("tabs", "the\tcat\tsat"),
    ]
    ctrl_results = []
    for label, s in controlled:
        l1 = s.split(" ")
        l2 = s.split()
        nt = len(enc(s))
        ctrl_results.append({
            "case": label,
            "input": s,
            "split_single_space": l1,
            "count_single_space": len(l1),
            "split_whitespace": l2,
            "count_whitespace": len(l2),
            "gpt2_tokens": nt,
            "fert_single_space": nt / len(l1),
            "fert_whitespace": nt / len(l2),
        })
        print(
            f"  {label:<18} split(' ')={l1!r} ({len(l1)}) vs split()={l2!r} ({len(l2)}) "
            f"| toks={nt} | tok/w: {nt/len(l1):.3f} vs {nt/len(l2):.3f}"
        )

    corpora = {}
    pairs = [
        ("sample_eng", SAMPLE_ENG),
        ("sample_hin", SAMPLE_HIN),
    ] + [(f"flores_raw_{c}", FLORES_RAW_DIR / f"{c}.devtest") for c in FLORES_LANGS]

    print("\n  Corpus impact (NFC=True, lowercase=True, isolating split mode ONLY):")
    print(f"  {'corpus':<22}{'w(sp\" \")':>10}{'w(sp())':>10}{'delta_w':>9}{'macro(sp\" \")':>14}{'macro(sp())':>13}{'delta%':>9}")
    for name, path in pairs:
        lines = read_lines_orig(path, nfc=True)
        m_sp = compute_metrics(lines, enc, lowercase=True, split_mode="single_space")
        m_ws = compute_metrics(lines, enc, lowercase=True, split_mode="whitespace")
        pct = (m_ws["macro_tok_per_word"] - m_sp["macro_tok_per_word"]) / m_sp["macro_tok_per_word"] * 100
        corpora[name] = {
            "words_single_space": m_sp["total_words"],
            "words_whitespace": m_ws["total_words"],
            "extra_empty_tokens": m_sp["total_words"] - m_ws["total_words"],
            "macro_single_space": m_sp["macro_tok_per_word"],
            "macro_whitespace": m_ws["macro_tok_per_word"],
            "delta_abs": m_ws["macro_tok_per_word"] - m_sp["macro_tok_per_word"],
            "delta_pct": pct,
            "micro_single_space": m_sp["micro_tok_per_word"],
            "micro_whitespace": m_ws["micro_tok_per_word"],
        }
        print(
            f"  {name:<22}{m_sp['total_words']:>10,}{m_ws['total_words']:>10,}"
            f"{m_sp['total_words']-m_ws['total_words']:>9,}"
            f"{m_sp['macro_tok_per_word']:>14.6f}{m_ws['macro_tok_per_word']:>13.6f}{pct:>+8.3f}%"
        )

    # Also isolate the exact effect on reported sample hin/eng ratio
    r_sp = corpora["sample_hin"]["macro_single_space"] / corpora["sample_eng"]["macro_single_space"]
    r_ws = corpora["sample_hin"]["macro_whitespace"] / corpora["sample_eng"]["macro_whitespace"]
    print(f"  Sample hin/eng macro ratio: split(' ')={r_sp:.6f} vs split()={r_ws:.6f} (delta={r_ws-r_sp:+.6f})")
    return {"controlled": ctrl_results, "corpora": corpora, "sample_ratio_sp": r_sp, "sample_ratio_ws": r_ws}


def test_b_lowercasing(enc) -> dict:
    print("\n=== TEST B: Lowercasing ===")
    controlled = [
        ("capitalized", "Bengaluru Airport handled record traffic in March."),
        ("uppercase_acronyms", "NASA and ISRO announced a GPU cluster update."),
        ("proper_nouns", "We visited Mysuru on Thursday near MG Road."),
        ("mixed_case", "iPhone MacBook PyTorch OpenAI GPT"),
        ("hindi_caseless", "बेंगलुरु में आज हल्की बारिश हो रही है।"),
    ]
    ctrl_results = []
    for label, s in controlled:
        nt_orig = len(enc(s))
        nt_low = len(enc(s.lower()))
        ctrl_results.append({
            "case": label,
            "orig": s,
            "lower": s.lower(),
            "tokens_orig": nt_orig,
            "tokens_lower": nt_low,
            "delta": nt_low - nt_orig,
            "pct": (nt_low - nt_orig) / nt_orig * 100,
        })
        print(
            f"  {label:<20} orig={nt_orig:>3} tok vs lower={nt_low:>3} tok "
            f"(delta={nt_low-nt_orig:+d}, {(nt_low-nt_orig)/nt_orig*100:+.1f}%)"
        )

    corpora = {}
    pairs = [
        ("sample_eng", SAMPLE_ENG),
        ("sample_hin", SAMPLE_HIN),
    ] + [(f"flores_raw_{c}", FLORES_RAW_DIR / f"{c}.devtest") for c in FLORES_LANGS]

    print("\n  Corpus impact (NFC=True, split=' ', isolating lowercasing ONLY):")
    print(f"  {'corpus':<22}{'tok(orig)':>11}{'tok(lower)':>11}{'delta_tok':>10}{'macro(orig)':>13}{'macro(lower)':>13}{'delta%':>9}")
    for name, path in pairs:
        lines = read_lines_orig(path, nfc=True)
        m_orig = compute_metrics(lines, enc, lowercase=False, split_mode="single_space")
        m_low = compute_metrics(lines, enc, lowercase=True, split_mode="single_space")
        pct = (m_low["macro_tok_per_word"] - m_orig["macro_tok_per_word"]) / m_orig["macro_tok_per_word"] * 100
        corpora[name] = {
            "tokens_orig": m_orig["total_tokens"],
            "tokens_lower": m_low["total_tokens"],
            "delta_tokens": m_low["total_tokens"] - m_orig["total_tokens"],
            "macro_orig": m_orig["macro_tok_per_word"],
            "macro_lower": m_low["macro_tok_per_word"],
            "delta_pct": pct,
            "tpc_orig": m_orig["macro_tok_per_codepoint"],
            "tpc_lower": m_low["macro_tok_per_codepoint"],
        }
        print(
            f"  {name:<22}{m_orig['total_tokens']:>11,}{m_low['total_tokens']:>11,}"
            f"{m_low['total_tokens']-m_orig['total_tokens']:>+10,}"
            f"{m_orig['macro_tok_per_word']:>13.6f}{m_low['macro_tok_per_word']:>13.6f}{pct:>+8.3f}%"
        )

    r_orig = corpora["sample_hin"]["macro_orig"] / corpora["sample_eng"]["macro_orig"]
    r_low = corpora["sample_hin"]["macro_lower"] / corpora["sample_eng"]["macro_lower"]
    fr_orig = corpora["flores_raw_hin_Deva"]["macro_orig"] / corpora["flores_raw_eng_Latn"]["macro_orig"]
    fr_low = corpora["flores_raw_hin_Deva"]["macro_lower"] / corpora["flores_raw_eng_Latn"]["macro_lower"]
    print(f"  Sample hin/eng macro ratio: orig={r_orig:.6f} vs lower={r_low:.6f} (delta={r_low-r_orig:+.6f})")
    print(f"  FLORES hin/eng macro ratio: orig={fr_orig:.6f} vs lower={fr_low:.6f} (delta={fr_low-fr_orig:+.6f})")
    return {"controlled": ctrl_results, "corpora": corpora, "sample_ratio_orig": r_orig, "sample_ratio_lower": r_low, "flores_hin_eng_orig": fr_orig, "flores_hin_eng_lower": fr_low}


def test_c_char_counting(enc) -> dict:
    print("\n=== TEST C: Character counting (code points vs graphemes vs UTF-8 bytes) ===")
    examples = [
        ("eng_word", "coffee"),
        ("eng_accent_nfc", unicodedata.normalize("NFC", "café")),
        ("eng_accent_nfd", unicodedata.normalize("NFD", "café")),
        ("hin_nukta_conjunct", "हफ़्ते"),
        ("hin_candrabindu", "पहुँची"),
        ("kan_zwj_zwnj", "ಎಪಿಸೋಡ್\u200cನಲ್ಲಿ"),
        ("tam_vowel_sign", "நீரிழிவு"),
        ("tel_conjunct", "ప్రస్తుతం"),
        ("mal_chillu_zwj", "സ്ഥാപിതമായത് മുതൽ\u200c"),
    ]
    ex_results = []
    for label, s in examples:
        ncp = len(s)
        ngc = grapheme_count(s)
        nb = len(s.encode("utf-8"))
        nt = len(enc(s))
        ex_results.append({
            "label": label,
            "text": s,
            "codepoints": ncp,
            "graphemes": ngc,
            "utf8_bytes": nb,
            "gpt2_tokens": nt,
            "zwj": s.count("\u200d"),
            "zwnj": s.count("\u200c"),
        })
        print(f"  {label:<20} {s!r:<26} cp={ncp:>2}  gc={ngc:>2}  bytes={nb:>2}  gpt2_tok={nt:>2}  (zwj={s.count(chr(0x200d))}, zwnj={s.count(chr(0x200c))})")

    print("\n  FLORES-200 raw corpus (NFC=False, case-preserved, GPT-2):")
    print(f"  {'lang':<10}{'tokens':>9}{'codepts':>10}{'graphemes':>11}{'utf8_B':>10}{'tok/cp':>9}{'tok/gc':>9}{'tok/B':>9}{'gc/cp':>8}{'B/cp':>8}")
    corp = {}
    for code in FLORES_LANGS:
        lines = read_lines_orig(FLORES_RAW_DIR / f"{code}.devtest", nfc=False)
        m = compute_metrics(lines, enc, lowercase=False, split_mode="whitespace")
        corp[code] = m
        print(
            f"  {code:<10}{m['total_tokens']:>9,}{m['total_codepoints']:>10,}"
            f"{m['total_graphemes']:>11,}{m['total_utf8_bytes']:>10,}"
            f"{m['micro_tok_per_codepoint']:>9.4f}{m['micro_tok_per_grapheme']:>9.4f}"
            f"{m['micro_tok_per_utf8_byte']:>9.4f}"
            f"{m['total_graphemes']/m['total_codepoints']:>8.3f}"
            f"{m['total_utf8_bytes']/m['total_codepoints']:>8.3f}"
        )
    return {"examples": ex_results, "flores_corpus": corp}


def test_d_macro_vs_micro(enc) -> dict:
    print("\n=== TEST D: Macro vs Micro averaging ===")
    toy = [
        "Hi",  # short
        "मुझे सुबह की चाय बहुत पसंद है।",  # short-ish Hindi example replaced below with English length contrast
    ]
    toy_eng = [
        "Okay.",  # 1 word
        "The quick brown fox jumps over the lazy dog near the quiet river bank every single morning.",  # 17 words
    ]
    m_toy = compute_metrics(toy_eng, enc, lowercase=False, split_mode="whitespace")
    print(f"  Controlled English toy ({len(toy_eng)} lines):")
    for s in toy_eng:
        nt, nw = len(enc(s)), len(s.split())
        print(f"    words={nw:>2}, tok={nt:>2}, ratio={nt/nw:.4f} | {s}")
    print(f"    macro={m_toy['macro_tok_per_word']:.6f} vs micro={m_toy['micro_tok_per_word']:.6f} (delta={m_toy['micro_tok_per_word']-m_toy['macro_tok_per_word']:+.6f})")

    pairs = [
        ("sample_eng", SAMPLE_ENG),
        ("sample_hin", SAMPLE_HIN),
    ] + [(f"flores_raw_{c}", FLORES_RAW_DIR / f"{c}.devtest") for c in FLORES_LANGS]

    print("\n  Corpus comparison (NFC=True, lowercase=True, split=' ' — isolating aggregation ONLY):")
    print(f"  {'corpus':<22}{'macro':>11}{'micro':>11}{'delta':>10}{'delta%':>9}")
    corp = {}
    for name, path in pairs:
        lines = read_lines_orig(path, nfc=True)
        m = compute_metrics(lines, enc, lowercase=True, split_mode="single_space")
        delta = m["micro_tok_per_word"] - m["macro_tok_per_word"]
        pct = delta / m["macro_tok_per_word"] * 100
        corp[name] = {
            "macro": m["macro_tok_per_word"],
            "micro": m["micro_tok_per_word"],
            "delta": delta,
            "delta_pct": pct,
            "total_tokens": m["total_tokens"],
            "total_words": m["total_words"],
        }
        print(f"  {name:<22}{m['macro_tok_per_word']:>11.6f}{m['micro_tok_per_word']:>11.6f}{delta:>+10.6f}{pct:>+8.3f}%")
    return {"toy_eng": {"lines": toy_eng, "macro": m_toy["macro_tok_per_word"], "micro": m_toy["micro_tok_per_word"]}, "corpora": corp}


def test_g_nfc(enc) -> dict:
    print("\n=== TEST G: Unicode NFC normalization (raw FLORES-200) ===")
    corpus_summary = {}
    selected_examples = {}
    print(f"  {'lang':<10}{'not_nfc':>8}{'tok(raw)':>10}{'tok(nfc)':>10}{'delta_tok':>10}{'cp(raw)':>9}{'cp(nfc)':>9}{'delta_cp':>9}{'delta_tok%':>11}")
    for code in FLORES_LANGS:
        raw_lines = read_lines_orig(FLORES_RAW_DIR / f"{code}.devtest", nfc=False)
        nfc_lines = read_lines_orig(FLORES_RAW_DIR / f"{code}.devtest", nfc=True)
        diff_indices = [i for i, (a, b) in enumerate(zip(raw_lines, nfc_lines)) if a != b]
        m_raw = compute_metrics(raw_lines, enc, lowercase=False, split_mode="whitespace")
        m_nfc = compute_metrics(nfc_lines, enc, lowercase=False, split_mode="whitespace")
        dtok = m_nfc["total_tokens"] - m_raw["total_tokens"]
        dcp = m_nfc["total_codepoints"] - m_raw["total_codepoints"]
        pct = dtok / m_raw["total_tokens"] * 100
        corpus_summary[code] = {
            "not_nfc_lines": len(diff_indices),
            "tokens_raw": m_raw["total_tokens"],
            "tokens_nfc": m_nfc["total_tokens"],
            "delta_tokens": dtok,
            "delta_tokens_pct": pct,
            "codepoints_raw": m_raw["total_codepoints"],
            "codepoints_nfc": m_nfc["total_codepoints"],
            "delta_codepoints": dcp,
            "changed_token_count_lines": sum(
                1 for i in diff_indices if len(enc(raw_lines[i])) != len(enc(nfc_lines[i]))
            ),
        }
        print(
            f"  {code:<10}{len(diff_indices):>8}{m_raw['total_tokens']:>10,}{m_nfc['total_tokens']:>10,}"
            f"{dtok:>+10,}{m_raw['total_codepoints']:>9,}{m_nfc['total_codepoints']:>9,}"
            f"{dcp:>+9,}{pct:>+10.4f}%"
        )
        if diff_indices:
            # Show first differing line
            i = diff_indices[0]
            a, b = raw_lines[i], nfc_lines[i]
            ta, tb = len(enc(a)), len(enc(b))
            selected_examples[code] = {
                "sentence_id": i + 1,
                "raw_cp": len(a),
                "nfc_cp": len(b),
                "delta_cp": len(b) - len(a),
                "raw_bytes": len(a.encode("utf-8")),
                "nfc_bytes": len(b.encode("utf-8")),
                "raw_tokens": ta,
                "nfc_tokens": tb,
                "delta_tokens": tb - ta,
                "raw_text": a,
                "nfc_text": b,
            }
            print(
                f"    example sid={i+1}: cp {len(a)}->{len(b)} ({len(b)-len(a):+d}), "
                f"bytes {len(a.encode('utf-8'))}->{len(b.encode('utf-8'))}, "
                f"gpt2_tok {ta}->{tb} ({tb-ta:+d})"
            )

    # Also check sample files
    sample_hin_raw = read_lines_orig(SAMPLE_HIN, nfc=False)
    sample_hin_nfc = read_lines_orig(SAMPLE_HIN, nfc=True)
    sample_eng_raw = read_lines_orig(SAMPLE_ENG, nfc=False)
    sample_eng_nfc = read_lines_orig(SAMPLE_ENG, nfc=True)
    print(f"  Sample files changed by NFC: eng={sum(a!=b for a,b in zip(sample_eng_raw, sample_eng_nfc))}, hin={sum(a!=b for a,b in zip(sample_hin_raw, sample_hin_nfc))}")
    return {"corpus_summary": corpus_summary, "selected_examples": selected_examples}


def test_sample_alignment_summary() -> dict:
    eng = SAMPLE_ENG.read_text("utf-8").splitlines()
    hin = SAMPLE_HIN.read_text("utf-8").splitlines()
    print("\n=== CONCEPTUAL CHECK A: Sample corpus size & alignment ===")
    print(f"  eng_sample.txt: {len(eng)} lines; hin_sample.txt: {len(hin)} lines")
    manual_mapping = {
        3: 3,   # I bought this book yesterday... <-> यह किताब मैंने कल ही खरीदी थी।
        4: 7,   # Children are playing cricket... <-> बच्चे मैदान में क्रिकेट खेल रहे हैं।
        5: 6,   # The train arrived exactly on time. <-> ट्रेन ठीक समय पर पहुँची।
        7: 10,  # Please keep the books in the cupboard. <-> किताबें अलमारी में रखी हैं।
        8: 4,   # We are visiting Mysuru next week. <-> हम अगले हफ़्ते मैसूर जा रहे हैं।
    }
    print(f"  Aligned at same line index: 1 / 10 (L3)")
    print(f"  Matched at different line indices: 4 / 10 (ENG 4↔HIN 7, ENG 5↔HIN 6, ENG 7↔HIN 10, ENG 8↔HIN 4)")
    print(f"  Unmatched sentences in each file: 5 / 10")
    return {"eng_lines": len(eng), "hin_lines": len(hin), "same_line_matches": 1, "shuffled_matches": 4, "unmatched_each": 5, "mapping": manual_mapping}


def main() -> None:
    enc = tiktoken.get_encoding("gpt2").encode
    results = {
        "tokenizer": "gpt2 (tiktoken)",
        "tiktoken_version": tiktoken.__version__,
        "regex_version": regex.__version__,
        "test_a_whitespace": test_a_whitespace(enc),
        "test_b_lowercasing": test_b_lowercasing(enc),
        "test_c_char_counting": test_c_char_counting(enc),
        "test_d_macro_vs_micro": test_d_macro_vs_micro(enc),
        "test_g_nfc": test_g_nfc(enc),
        "conceptual_sample_alignment": test_sample_alignment_summary(),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved JSON evidence to {OUT_JSON}")


if __name__ == "__main__":
    main()
