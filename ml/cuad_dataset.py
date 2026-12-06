"""Turn CUAD v1 into a clause-level, multi-label classification dataset.

CUAD (Contract Understanding Atticus Dataset, Hendrycks et al., 2021) has 510 commercial
contracts in which lawyers highlighted the spans that belong to 41 clause types. CUAD is
published as extractive QA; here every contract is split into paragraphs ("segments") and a
segment gets label ``c`` when a lawyer-highlighted span of type ``c`` overlaps it.

The five metadata types (document name, parties, dates) are dropped because they are
facts to extract, not clauses to classify, leaving 36 clause types. The official CUAD
split is kept: 408 training contracts and 102 test contracts, so no contract appears in both.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

CUAD_URL = "https://raw.githubusercontent.com/TheAtticusProject/cuad/main/data.zip"
CUAD_SHA256 = "f8161d18bea4e9c05e78fa6dda61c19c846fb8087ea969c172753bc2f45b999a"
CACHE_DIR = Path(os.environ.get("CUAD_CACHE_DIR", Path.home() / ".cache" / "contract-risk" / "cuad"))
METADATA_TYPES = {"Document Name", "Parties", "Agreement Date", "Effective Date", "Expiration Date"}
SPLIT_FILES = {"train": "train_separate_questions.json", "test": "test.json"}

_PARAGRAPH_RE = re.compile(r"[^\n]+(?:\n(?!\s*\n)[^\n]+)*")
_SENTENCE_BREAK_RE = re.compile(r"(?<=[.;:])\s+(?=[A-Z(])")


@dataclass(frozen=True)
class Segment:
    contract: str
    text: str
    labels: tuple[str, ...]


def download(cache_dir: Path = CACHE_DIR) -> Path:
    """Download and unzip CUAD once (18 MB, SHA-256 checked). Returns the folder with the JSON files."""
    out = cache_dir / "raw"
    if all((out / f).exists() for f in SPLIT_FILES.values()):
        return out
    cache_dir.mkdir(parents=True, exist_ok=True)
    archive = cache_dir / "data.zip"
    if not archive.exists():
        urllib.request.urlretrieve(CUAD_URL, archive)  # noqa: S310 - fixed https URL
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != CUAD_SHA256:
        archive.unlink()
        raise RuntimeError(f"CUAD checksum mismatch: {digest}")
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(out)
    return out


def split_segments(text: str, max_chars: int = 1200, min_chars: int = 25) -> list[tuple[int, int]]:
    """Split a contract into paragraph spans; very long paragraphs are cut at sentence ends."""
    spans: list[tuple[int, int]] = []
    for m in _PARAGRAPH_RE.finditer(text):
        start, end = m.start(), m.end()
        if len(text[start:end].strip()) < min_chars:
            continue
        if end - start <= max_chars:
            spans.append((start, end))
            continue
        cur = start
        for sm in _SENTENCE_BREAK_RE.finditer(text, start, end):
            if sm.start() - cur >= max_chars // 2:
                spans.append((cur, sm.start()))
                cur = sm.end()
        spans.append((cur, end))
    return spans


def clause_type(question_id: str) -> str:
    """'CONTRACT__Cap On Liability_3' -> 'Cap On Liability'."""
    return re.sub(r"_\d+$", "", question_id.split("__")[-1])


def _overlap(a: int, b: int, s: int, e: int) -> int:
    return min(b, e) - max(a, s)


def load_split(split: str, cache_dir: Path = CACHE_DIR) -> list[Segment]:
    path = download(cache_dir) / SPLIT_FILES[split]
    segments: list[Segment] = []
    for doc in json.loads(path.read_text())["data"]:
        para = doc["paragraphs"][0]
        text = para["context"]
        spans = [
            (a["answer_start"], a["answer_start"] + len(a["text"]), clause_type(q["id"]))
            for q in para["qas"]
            if clause_type(q["id"]) not in METADATA_TYPES
            for a in q["answers"]
        ]
        for s, e in split_segments(text):
            # a segment carries a label when it holds most of a highlighted span (or 20+ chars of a long one)
            labels = sorted({c for a, b, c in spans if _overlap(a, b, s, e) > 0 and _overlap(a, b, s, e) >= min(20, b - a)})
            segments.append(Segment(doc["title"], text[s:e], tuple(labels)))
    return segments
