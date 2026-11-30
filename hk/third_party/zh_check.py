#!/usr/bin/env python3
"""HK Traditional Chinese variant checker & Cantonese word-aware caption wrapper.

Uses bundled OpenCC HK variant tables (Apache-2.0) and rime-cantonese word
dictionary (CC-BY-4.0) with zero mandatory third-party pip dependencies
(optionally uses opencc if installed).
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent
OPENCC_DIR = ROOT / "cantonese_qa" / "opencc-hk"
RIME_DICT = ROOT / "cantonese_qa" / "rime-cantonese" / "jyut6ping3.words.dict.yaml"

CJK_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
PUNCT_NO_START = set("，。、！？：；」』）》】…—·.,!?:;)]}")


def _load_opencc_table(path: Path) -> dict[str, list[str]]:
    tbl: dict[str, list[str]] = {}
    if not path.exists():
        return tbl
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "\t" not in line:
            continue
        k, v = line.split("\t", 1)
        tbl[k] = v.split()
    return tbl


class HKVariantChecker:
    """Flags Simplified Chinese and non-HK Traditional variant characters."""

    def __init__(self) -> None:
        self.hk_variants = _load_opencc_table(OPENCC_DIR / "HKVariants.txt")
        self.hk_rev_phrases = _load_opencc_table(OPENCC_DIR / "HKVariantsRevPhrases.txt")
        self.st_chars = _load_opencc_table(OPENCC_DIR / "STCharacters.txt")
        self.ts_chars = _load_opencc_table(OPENCC_DIR / "TSCharacters.txt")
        # Characters that are strictly Simplified (appear as S->T key with different T,
        # and are NOT themselves valid Traditional keys in TSCharacters).
        self.strict_simplified: dict[str, str] = {}
        for s, t_list in self.st_chars.items():
            if s not in t_list and s not in self.ts_chars:
                self.strict_simplified[s] = t_list[0]
        # HK standard preferences where standard/TW Traditional differs from HK form.
        self.non_hk_map: dict[str, str] = {}
        for std_ch, hk_list in self.hk_variants.items():
            if hk_list and hk_list[0] != std_ch:
                self.non_hk_map[std_ch] = hk_list[0]

    def check_text(self, text: str) -> list[dict]:
        issues: list[dict] = []
        if not text:
            return issues
        for idx, ch in enumerate(text):
            if ch in self.strict_simplified:
                issues.append({
                    "pos": idx,
                    "char": ch,
                    "suggested": self.strict_simplified[ch],
                    "kind": "simplified_char",
                    "context": text[max(0, idx - 6): idx + 7],
                })
            elif ch in self.non_hk_map:
                issues.append({
                    "pos": idx,
                    "char": ch,
                    "suggested": self.non_hk_map[ch],
                    "kind": "non_hk_variant",
                    "context": text[max(0, idx - 6): idx + 7],
                })
        return issues


class CantoneseSegmenter:
    """Greedy longest-match Chinese word segmenter backed by rime-cantonese."""

    def __init__(self, dict_path: Path = RIME_DICT) -> None:
        self.words: set[str] = set()
        self.max_len = 1
        in_body = False
        if dict_path.exists():
            for line in dict_path.read_text(encoding="utf-8").splitlines():
                if not in_body:
                    if line.strip() == "...":
                        in_body = True
                    continue
                if not line or line.startswith("#"):
                    continue
                w = line.split("\t", 1)[0].strip()
                if len(w) >= 2:
                    self.words.add(w)
                    if len(w) > self.max_len:
                        self.max_len = min(len(w), 12)

    def segment(self, text: str) -> list[str]:
        tokens: list[str] = []
        i, n = 0, len(text)
        while i < n:
            ch = text[i]
            if CJK_RE.match(ch):
                matched = None
                for length in range(min(self.max_len, n - i), 1, -1):
                    cand = text[i: i + length]
                    if cand in self.words:
                        matched = cand
                        break
                if matched:
                    tokens.append(matched)
                    i += len(matched)
                else:
                    tokens.append(ch)
                    i += 1
            elif ch.isspace():
                tokens.append(ch)
                i += 1
            elif ch.isascii() and (ch.isalnum() or ch in "$-.'%:/+"):
                j = i + 1
                while j < n and text[j].isascii() and (text[j].isalnum() or text[j] in "$-.'%:/+"):
                    j += 1
                tokens.append(text[i:j])
                i = j
            else:
                tokens.append(ch)
                i += 1
        return tokens

    def wrap(self, text: str, max_units: float = 13.0) -> list[str]:
        """Wrap text into lines without breaking Cantonese/Chinese words mid-word.

        CJK chars count as 1.0 unit; ASCII chars count as 0.55 units.
        """
        def units(s: str) -> float:
            return sum(1.0 if CJK_RE.match(c) or ord(c) > 127 else 0.55 for c in s)

        tokens = self.segment(text)
        # Attach trailing punctuation that must not start a line to the previous token
        merged: list[str] = []
        for tok in tokens:
            if tok in PUNCT_NO_START and merged:
                merged[-1] += tok
            else:
                merged.append(tok)

        lines: list[str] = []
        cur = ""
        cur_u = 0.0
        for tok in merged:
            if not cur and tok.isspace():
                continue
            tu = units(tok)
            if cur and (cur_u + tu > max_units):
                lines.append(cur.rstrip())
                if tok.isspace():
                    cur, cur_u = "", 0.0
                else:
                    cur, cur_u = tok, tu
            else:
                cur += tok
                cur_u += tu
        if cur.strip():
            lines.append(cur.rstrip())
        return lines


def extract_cjk_strings(obj, path: str = "") -> Iterable[tuple[str, str]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from extract_cjk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from extract_cjk_strings(v, f"{path}[{i}]")
    elif isinstance(obj, str) and CJK_RE.search(obj):
        yield path, obj


def audit_job_file(path: Path, checker: HKVariantChecker, seg: CantoneseSegmenter, max_units: float = 13.0) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    findings = []
    wrap_diffs = []
    cjk_count = 0
    for field_path, text in extract_cjk_strings(data):
        cjk_count += 1
        issues = checker.check_text(text)
        if issues:
            findings.append({"field": field_path, "text": text, "issues": issues})
        # Check if naive fixed-width wrap would split a multi-char Cantonese word
        if len(text) > int(max_units):
            naive = [text[i:i + int(max_units)] for i in range(0, len(text), int(max_units))]
            smart = seg.wrap(text, max_units=max_units)
            if naive != smart:
                wrap_diffs.append({"field": field_path, "text": text, "naive": naive, "segmented": smart})
    return {
        "file": str(path),
        "cjk_fields_scanned": cjk_count,
        "variant_findings": findings,
        "wrap_improvements": len(wrap_diffs),
        "sample_wrap_diffs": wrap_diffs[:3],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Check HK Chinese variants & word-aware wrap on job.json files.")
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--max-units", type=float, default=13.0)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    checker = HKVariantChecker()
    seg = CantoneseSegmenter()
    results = [audit_job_file(p, checker, seg, max_units=args.max_units) for p in args.files]
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return
    for r in results:
        print(f"=== {r['file']} ===")
        print(f"  CJK fields scanned: {r['cjk_fields_scanned']} | variant flags: {sum(len(f['issues']) for f in r['variant_findings'])} | wrap improvements: {r['wrap_improvements']}")
        for f in r["variant_findings"]:
            for iss in f["issues"]:
                print(f"    [{iss['kind']}] {f['field']}: '{iss['char']}' -> '{iss['suggested']}' in ...{iss['context']}...")
        for wd in r["sample_wrap_diffs"][:2]:
            print(f"    [wrap] {wd['field']}: naive={wd['naive']} | seg={wd['segmented']}")


if __name__ == "__main__":
    main()
