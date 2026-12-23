"""Keyword compaction and sentence splitting for retrieval and memory."""

import re


def _compact_keywords(kw: str, max_terms: int = 15) -> str:
    """Deduplicate and cap a formalize / extract_keywords keyword string.

    The extraction prompt asks the model for 3-10 terms *plus* 2-3 synonyms each,
    which models answer with a 40-60 word redundant synonym run (e.g. "average
    distance left field line MLB retractable roof stadiums 2024 ... retractable
    dome covered stadium mean distance outfield" — ~350 chars). Appending that
    whole run onto the query diluted the vector leg and dragged BM25 onto
    unrelated docs. This keeps the recall terms but drops the redundancy:
    dedupe (preserving order) and cap at ``max_terms`` so it stays a compact
    hint instead of a pollution source. Accepts both space- and comma-separated
    input (single-turn extract_keywords emits spaces; multi-turn formalize
    emits commas).
    """
    if not kw:
        return ""
    tokens = re.split(r"[,\s]+", (kw or "").strip())
    seen: list[str] = []
    for t in tokens:
        t = t.strip()
        if not t:
            continue
        if t not in seen:
            seen.append(t)
        if len(seen) >= max_terms:
            break
    return " ".join(seen)


# Sentence terminators: Chinese 。！？；, English ! ? ;, newline, and a
# digit-guarded English period (so "3.14" / "v1.2" don't split).
_SENT_END = re.compile(r"[。！？；!?;]+|(?<!\d)\.(?!\d)")

# Block-level HTML elements and markdown tables are kept ATOMIC — never split by
# sentence terminators — so a whole table / list / block counts as ONE "sentence"
# when searching the evidence stored in memory.
_HTML_TAG = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>")

# Only BLOCK-level containers are protected. Inline tags (<b>, <i>, <a>, <span>,
# <em>, <strong>, <code>, ...) are deliberately excluded so ordinary prose that
# contains inline formatting still splits into sentences normally.
_HTML_BLOCK_TAGS = {
    "table",
    "thead",
    "tbody",
    "tfoot",
    "tr",
    "td",
    "th",
    "caption",
    "colgroup",
    "ul",
    "ol",
    "li",
    "dl",
    "dt",
    "dd",
    "div",
    "p",
    "pre",
    "blockquote",
    "section",
    "article",
    "aside",
    "nav",
    "main",
    "figure",
    "figcaption",
    "header",
    "footer",
    "address",
    "details",
    "summary",
    "form",
    "fieldset",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
}

# Markdown table: a header row with a pipe, a separator row of dashes/colons/
# pipes, then zero+ body rows with a pipe.
_MD_TABLE = re.compile(
    r"^[ \t]*\|?[^\n]*\|[^\n]*\r?\n"
    r"[ \t]*\|?[ \t]*:?-{1,}:?[ \t]*(?:\|[ \t]*:?-{1,}:?[ \t]*)+\|?[ \t]*\r?\n"
    r"(?:[ \t]*\|?[^\n]*\|[^\n]*\r?\n?)*",
    re.MULTILINE,
)


def _html_block_spans(text: str) -> list[tuple[int, int]]:
    """Outermost balanced block-level HTML element spans (nesting-aware).

    Uses a tag stack (not a regex) so nested elements (e.g. a ``<table>`` with
    ``<td>``s, or nested ``<div>``s) yield ONE span for the outermost element and
    are never truncated at the first close tag the way a non-greedy regex would.
    Unclosed / stray tags are ignored (that region just falls back to plain
    sentence splitting).
    """
    spans: list[tuple[int, int]] = []
    stack: list[tuple[str, int]] = []
    for m in _HTML_TAG.finditer(text):
        name = m.group(2).lower()
        if name not in _HTML_BLOCK_TAGS:
            continue
        if m.group(1):  # closing tag </name>
            for i in range(len(stack) - 1, -1, -1):
                if stack[i][0] == name:
                    start = stack[i][1]
                    del stack[i:]
                    if not stack:  # closed an outermost block
                        spans.append((start, m.end()))
                    break
            # a stray </name> with no matching open is ignored
        elif not m.group(3).rstrip().endswith("/"):  # opening (skip self-closing)
            stack.append((name, m.start()))
    return spans


def _protected_spans(text: str) -> list[tuple[int, int]]:
    """Non-overlapping ``(start, end)`` spans kept atomic, in order.

    Covers block-level HTML elements and markdown tables; overlapping spans are
    merged (unioned) so a match that straddles two is never split.
    """
    spans = _html_block_spans(text)
    spans += [(m.start(), m.end()) for m in _MD_TABLE.finditer(text)]
    spans.sort()
    merged: list[tuple[int, int]] = []
    last_end = -1
    for s, e in spans:
        if s < last_end:  # overlaps an already-kept span -> union it in
            if e > last_end:
                merged[-1] = (merged[-1][0], e)
                last_end = e
            continue
        merged.append((s, e))
        last_end = e
    return merged


def _split_plain(text: str) -> list[str]:
    """Terminator-based sentence split, keeping each terminator attached."""
    sents: list[str] = []
    start = 0
    for m in _SENT_END.finditer(text):
        end = m.end()
        seg = text[start:end]
        if seg.strip():
            sents.append(seg)
        start = end
    if start < len(text):
        tail = text[start:]
        if tail.strip():
            sents.append(tail)
    return sents


def _split_sentences(text: str) -> list[str]:
    """Split ``text`` into sentences, keeping each terminator attached.

    Block-level HTML elements (``<table>``, ``<div>``, ``<p>``, ``<ul>``, ... —
    see :data:`_HTML_BLOCK_TAGS`) and markdown tables are treated as a single
    atomic sentence and are never split internally, so a keyword falling inside
    one keeps the whole block together.
    """
    if not text:
        return []
    spans = _protected_spans(text)
    if not spans:
        return _split_plain(text)

    sents: list[str] = []
    pos = 0
    for s, e in spans:
        if s > pos:
            sents.extend(_split_plain(text[pos:s]))
        block = text[s:e]
        if block.strip():
            sents.append(block)
        pos = e
    if pos < len(text):
        sents.extend(_split_plain(text[pos:]))
    return sents
