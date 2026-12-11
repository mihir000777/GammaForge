"""
grammaforge/core/quality.py

Dataset-level quality metrics reported for every run:

  * instruction faithfulness  - every identifier / literal an instruction names
                                must exist in the paired program (precision), and
                                generate-instructions should mention most of the
                                program's identifiers (recall)
  * diversity                 - distinct-n over responses and instructions,
                                mean pairwise token-Jaccard between programs,
                                number of distinct AST shapes
  * seed resemblance          - share of program identifiers / literals that come
                                from (or are recombined from) the seed vocabulary
"""
from __future__ import annotations

import random
import re

_ENTITY_SPAN = re.compile(r"`([^`]+)`|\"([^\"]*)\"|(?<![\w`])'([^'\n]*)'(?![\w])")
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_\-]*|\d+(?:\.\d+)?")


def _norm(s: str) -> str:
    return s.strip().strip('"').strip("'").lower()


def program_atoms(program: str) -> set[str]:
    atoms = {_norm(m) for m in _WORD.findall(program)}
    atoms |= {_norm(s) for s in re.findall(r'"[^"]*"|\'[^\']*\'', program)}
    return atoms


def instruction_entities(instruction: str) -> set[str]:
    """Identifiers / literals an instruction explicitly names (in backticks or quotes).
    Code blocks are excluded (they are copied from the program, not claims)."""
    text = re.sub(r"```.*?```", " ", instruction, flags=re.DOTALL)
    ents: set[str] = set()
    for m in _ENTITY_SPAN.finditer(text):
        span = next(g for g in m.groups() if g is not None)
        if m.group(2) is not None or m.group(3) is not None:
            ents.add(_norm(span))
        for w in _WORD.findall(span):
            ents.add(_norm(w))
    return {e for e in ents if e}


def faithfulness(instruction: str, program: str, program_entities: set[str]) -> tuple[float, float]:
    """(precision, recall). precision: named entities that exist in the program.
    recall: program entities that the instruction mentions."""
    atoms = program_atoms(program)
    named = instruction_entities(instruction)
    precision = (sum(1 for e in named if e in atoms) / len(named)) if named else 1.0
    lowered = instruction.lower()
    ents = {_norm(e) for e in program_entities if _norm(e)}
    recall = (sum(1 for e in ents if e in lowered) / len(ents)) if ents else 1.0
    return precision, recall


def distinct_n(texts: list[str], n: int) -> float:
    total, uniq = 0, set()
    for t in texts:
        toks = t.split()
        grams = [tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)]
        total += len(grams)
        uniq.update(grams)
    return round(len(uniq) / total, 4) if total else 1.0


def mean_pairwise_jaccard(programs: list[str], max_pairs: int = 3000, seed: int = 0) -> float:
    sets = [frozenset(p.split()) for p in programs]
    if len(sets) < 2:
        return 0.0
    rng = random.Random(seed)
    pairs = [(i, j) for i in range(len(sets)) for j in range(i + 1, len(sets))]
    if len(pairs) > max_pairs:
        pairs = rng.sample(pairs, max_pairs)
    tot = 0.0
    for i, j in pairs:
        a, b = sets[i], sets[j]
        tot += len(a & b) / len(a | b) if (a | b) else 0.0
    return round(tot / len(pairs), 4)


def seed_vocab_share(program_entity_lists: list[set[str]], seed_vocab: set[str], seed_parts: set[str]) -> float:
    """Share of identifier/literal values that are seed values or built from seed sub-words."""
    total = hit = 0
    for ents in program_entity_lists:
        for e in ents:
            total += 1
            if e in seed_vocab:
                hit += 1
            else:
                parts = [p for p in re.split(r"[_\-]+", e.lower()) if p]
                if parts and all(p in seed_parts for p in parts):
                    hit += 1
    return round(hit / total * 100, 1) if total else 100.0
