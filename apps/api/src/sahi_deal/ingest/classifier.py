"""Keyword classifier: picks categories from the DB's own keywords, never invents one."""

import logging
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

OTHER_SLUG = "other"
# \w drops Devanagari matras/virama, so the block is listed explicitly. Hyphens split words.
_TOKEN = re.compile(r"[\w'\u0900-\u097F]+")


def _singular(word: str) -> str:
    """Drop a plural `s` (shoes -> shoe); applied to names and keywords alike, so both agree."""
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def padded(text: str) -> str:
    """Lowercased singular words, single-spaced, padded: ` phrase ` finds whole-word phrases."""
    words = _TOKEN.findall(text.lower().replace("\u2019", "'"))
    return " " + " ".join(_singular(w) for w in words) + " "


@dataclass(frozen=True)
class Node:
    """A category row as the classifier sees it: a root has `parent_id` None."""

    id: int
    slug: str
    parent_id: int | None
    keywords: list[str]
    # The keywords in `padded` form, computed once per node (blank ones dropped).
    phrases: frozenset[str] = field(init=False, compare=False, repr=False)

    def __post_init__(self) -> None:
        phrases = frozenset(padded(k) for k in self.keywords)
        object.__setattr__(self, "phrases", frozenset(p for p in phrases if p.strip()))


def _score(text: str, phrases: frozenset[str]) -> int:
    """Distinct phrases found in the padded `text` (plain substring search: linear, no regex)."""
    return sum(1 for p in phrases if p in text)


def _phrases_of(nodes: list[Node]) -> frozenset[str]:
    return frozenset(p for n in nodes for p in n.phrases)


def _unique_best(scores: dict[int, int]) -> int | None:
    """The id with the highest score when it is at least 1 and no one else shares it."""
    best = max(scores.values(), default=0)
    winners = [i for i, s in scores.items() if s == best]
    return winners[0] if best >= 1 and len(winners) == 1 else None


def classify(name: str, hint: str | None, nodes: list[Node]) -> tuple[int, int | None, bool]:
    """Return (category_id, subcategory_id, needs_review), all ids taken from `nodes`.

    With `hint` (a root slug) the root is fixed and only its children are scored. Without one,
    each root is scored by the distinct keywords of itself and its children, then its children
    pick the subcategory. No unique root goes to `other`. Whenever no subcategory wins the row is
    flagged, so a later keyword change reclassifies it. The score is the number of distinct
    keywords found as whole words (hyphens split, plurals folded) in `name`.
    """
    other = next((n for n in nodes if n.slug == OTHER_SLUG and n.parent_id is None), None)
    if other is None:
        raise ValueError(f"no {OTHER_SLUG!r} category; run the category migration")
    roots = [n for n in nodes if n.parent_id is None and n is not other]
    children = {r.id: [n for n in nodes if n.parent_id == r.id] for r in roots}
    text = padded(name)

    root = next((r for r in roots if r.slug == hint), None) if hint else None
    if hint and root is None:
        logger.warning("unknown category hint %r ignored", hint)
    if root is None:
        scores = {r.id: _score(text, _phrases_of([r, *children[r.id]])) for r in roots}
        root_id = _unique_best(scores)
        if root_id is None:
            return other.id, None, True
        root = next(r for r in roots if r.id == root_id)
    sub_id = _unique_best({c.id: _score(text, c.phrases) for c in children[root.id]})
    return root.id, sub_id, sub_id is None
