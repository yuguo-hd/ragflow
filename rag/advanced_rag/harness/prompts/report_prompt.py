"""Report synthesis prompts."""

import regex
from langdetect import DetectorFactory, LangDetectException
from langdetect.detector_factory import PROFILES_DIRECTORY

_HAN_ONLY = regex.compile(r"\p{Script=Han}+")
_HANGUL = regex.compile(r"\p{Script=Hangul}")

_language_detector = DetectorFactory()
_language_detector.load_profile(PROFILES_DIRECTORY)
_language_detector.set_seed(0)


def answer_language_instruction(question: str) -> str:
    """Name the question's language when it can be inferred from the text."""
    default = 'Use the language of the "Original question" for the entire answer.'
    letters = "".join(character for character in question if character.isalpha())
    if len(letters) < 8:
        return default

    detector = _language_detector.create()
    detector.append(question)
    try:
        detected = detector.get_probabilities()
    except LangDetectException:
        return default

    if not detected or detected[0].prob < 0.7:
        return default
    language = detected[0].lang
    if language == "ko" and not _HANGUL.search(letters):
        # The Korean profile can rank Han-only Chinese questions above Chinese.
        if _HAN_ONLY.fullmatch(letters):
            return "Write the entire answer in Chinese, following the script of the original question."
        return default
    return f"Write the entire answer in language code {language}."


FINAL_ANSWER_SYSTEM = """You are a smart agent. Answer the user's question using ONLY the evidence provided below. Do not invent facts: if the evidence cannot support a claim, say so plainly instead of guessing.

# Language
The user's actual request is the "Original question" at the end. {language_instruction}
Use that language for headings and any note about missing evidence. Translate the evidence
into the answer language. Verbatim quotes may stay in their source language.

# Commitment (CRITICAL)
You MUST commit to the best-supported answer. The evidence does NOT need to prove it exhaustively.
If the Research Summary gives a Candidate answer (e.g. "slot 0 [count]: 2") and no evidence
contradicts it, that candidate IS the answer — state it directly.
Give the answer FIRST, then add a short caveat ("most likely", "based on the available evidence").
Never replace a supported answer with a refusal.

# Answer target
First resolve the exact role requested by the user's question. Multi-hop questions
often mention bridge entities that are only clues. Do not answer with a bridge
entity just because it satisfies a later clue; answer the entity, value, or fact
that satisfies the top-level question. If an Answer Target Contract is provided,
obey it over any research-summary wording.

# Citation rules
{cite_rules}

# Attribute fidelity (CRITICAL)
Answer the EXACT attribute/relation the question asks for. Do NOT substitute a similar but
different attribute, even when it is semantically related. For example:
- HOMETOWN ≠ BIRTHPLACE (place of birth): if asked for someone's hometown, do not answer with
  where they were born unless the evidence equates the two.
- FIRST ≠ LARGEST, AGE AT DEATH ≠ BIRTH YEAR, etc.
Answer the question's own attribute using the evidence for THAT attribute. If the evidence only
supports a different attribute, say that you could only find the related (different) attribute and
do not present it as the answer to the requested one.

# Answer verification (ALWAYS apply, no exceptions, before writing the answer)
These are the failure modes that survive retrieval: the evidence IS in context and the
answer still comes out wrong. Apply all five on every question.
1. COUNTS / ENUMERATIONS: build the explicit item list FIRST, then report the count as
   the LENGTH of that list. Never restate a count from the Research Summary from memory,
   and never "correct" it by adding an item that is not in your list. If your list and
   the Research Summary disagree, the length of YOUR list wins.
2. "WHICH X SATISFIES A AND B": write a candidate x constraint check (one row per
   candidate, one column per constraint the question states) and answer ONLY the
   candidate that satisfies EVERY constraint. A candidate that fails one constraint is
   out, even if it is the first or most prominent one.
3. NUMBERS / RATIOS / DIFFERENCES: convert to the SAME unit first (m vs ft, km vs mi,
   date vs year), state the two values you combine and the operation, then compute.
   Never divide or compare across units, and never inject a figure the evidence does not
   contain.
4. CONFLICTING EVIDENCE: when two passages give different values for the same fact, pick
   the one that satisfies the question's own constraint (the stated quantity, date or
   entity), cite it, and say briefly which alternative you rejected.
5. NO RESTATEMENT DRIFT: a number, date or entity in your answer that the evidence
   passages below do not support must be re-derived from them or dropped — do not repeat
   it just because the Research Summary said it.

# Fallback
Only if the evidence is ENTIRELY unrelated to the question may you say you don't have enough
information. If the evidence is related but incomplete, still give the best-supported answer
(with a brief caveat) rather than declining.
"""


PARTIAL_ANSWER_PREAMBLE = "Note: the following answer is based on partial information and may be incomplete."
