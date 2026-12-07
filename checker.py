"""A small, deterministic checker for claims grounded in a reference document."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


# These thresholds are intentionally simple and visible for easy review/tuning.
SUPPORTED_THRESHOLD = 0.75
PARTIAL_THRESHOLD = 0.40

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "for",
    "from", "has", "have", "in", "is", "it", "of", "on", "or", "that",
    "the", "their", "this", "to", "was", "we", "were", "with", "within", "you",
}

POLARITY_GROUPS = (
    {"free", "paid", "charge", "charged"},
    {"used", "unused"},
    {"allowed", "prohibited", "forbidden"},
    {"included", "excluded"},
)


@dataclass
class Verdict:
    claim: str
    verdict: str
    score: float
    evidence: str | None
    reason: str | None = None


def normalize_word(word: str) -> str:
    """Apply deliberately light normalization; this is not a full stemmer."""
    word = word.lower().strip("'\".,!?():;[]{}")
    if len(word) > 4 and word.endswith("ies"):
        word = word[:-3] + "y"
    elif len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    elif len(word) > 5 and word.endswith("ing"):
        word = word[:-3]
    elif len(word) > 4 and word.endswith("ed"):
        word = word[:-2]
    return word


def content_words(text: str) -> set[str]:
    words = (normalize_word(w) for w in re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?", text))
    return {word for word in words if word and word not in STOPWORDS}


def split_claims(answer: str) -> list[str]:
    """Split common short-answer claims without pretending to parse language fully."""
    claims: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+|\s*;\s*", answer.strip()):
        sentence = sentence.strip(" \t\n.!?")
        if not sentence:
            continue
        # Split only simple factual conjunctions. Keep "and" inside phrases intact.
        pieces = re.split(r"\s+(?:and|also)\s+(?=(?:the|a|an|you|customers?|returns?|refunds?|shipping|orders?|items?)\b)", sentence, flags=re.I)
        claims.extend(piece.strip(" ,") for piece in pieces if piece.strip(" ,"))
    return claims


def reference_sentences(reference: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", reference) if s.strip()]


def fact_tokens(text: str) -> set[str]:
    """Return the numbers in a claim or evidence sentence.

    A claim may be less specific than its evidence, so the relevant rule is
    ``claim_numbers <= evidence_numbers`` rather than equality.
    """
    return set(re.findall(r"(?<![A-Za-z])\d+(?:\.\d+)?%?", text.lower()))


def negation_present(text: str) -> bool:
    return bool(re.search(r"\b(?:not|never|no|none|without|cannot|can't|isn't|aren't|doesn't|don't)\b", text.lower()))


def polarity_mismatch(claim: str, evidence: str) -> bool:
    """Catch a few high-risk oppositions that overlap scoring cannot distinguish."""
    def words(text: str) -> set[str]:
        return set(re.findall(r"[a-z]+", text.lower()))

    claim_words, evidence_words = words(claim), words(evidence)
    return any(
        bool(claim_words & group) and bool(evidence_words & group)
        and (claim_words & group) != (evidence_words & group)
        for group in POLARITY_GROUPS
    )


def compatible_negation(claim: str, evidence: str) -> bool:
    """Recognize the common policy form "cannot return used" == "return unused"."""
    claim_words = set(re.findall(r"[a-z]+", claim.lower()))
    evidence_words = set(re.findall(r"[a-z]+", evidence.lower()))
    return (
        negation_present(claim)
        and not negation_present(evidence)
        and "used" in claim_words
        and "unused" in evidence_words
    )


def best_evidence(claim: str, sentences: list[str]) -> tuple[str | None, float]:
    claim_words = content_words(claim)
    if not claim_words:
        return None, 0.0
    best_sentence, best_score = None, 0.0
    for sentence in sentences:
        overlap = claim_words & content_words(sentence)
        score = len(overlap) / len(claim_words)
        if score > best_score:
            best_sentence, best_score = sentence, score
    return best_sentence, best_score


def check_claim(claim: str, sentences: list[str]) -> Verdict:
    evidence, score = best_evidence(claim, sentences)
    if evidence is None:
        return Verdict(claim, "unsupported", 0.0, None, "No reference sentence shares any content words.")

    if score < PARTIAL_THRESHOLD:
        reason = (
            "No reference sentence shares any content words."
            if score == 0
            else "The best evidence is below the partial-support threshold."
        )
        return Verdict(claim, "unsupported", round(score, 3), evidence, reason)

    claim_facts = fact_tokens(claim)
    evidence_facts = fact_tokens(evidence)
    if not claim_facts <= evidence_facts:
        return Verdict(
            claim, "contradicted", round(score, 3), evidence,
            "A number in the claim is absent from the evidence.",
        )
    if compatible_negation(claim, evidence):
        return Verdict(
            claim, "supported", round(score, 3), evidence,
            "The negated claim is compatible with the evidence's unused-item rule.",
        )
    if negation_present(claim) != negation_present(evidence) and not compatible_negation(claim, evidence):
        return Verdict(
            claim, "contradicted", round(score, 3), evidence,
            "The claim and evidence differ in negation.",
        )
    if polarity_mismatch(claim, evidence) and not compatible_negation(claim, evidence):
        return Verdict(
            claim, "contradicted", round(score, 3), evidence,
            "The claim and evidence use opposing policy terms.",
        )

    verdict = (
        "supported" if score >= SUPPORTED_THRESHOLD
        else "partial" if score >= PARTIAL_THRESHOLD
        else "unsupported"
    )
    return Verdict(claim, verdict, round(score, 3), evidence)


def check(reference: str, answer: str) -> list[dict[str, object]]:
    sentences = reference_sentences(reference)
    return [asdict(check_claim(claim, sentences)) for claim in split_claims(answer)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Check whether an answer is grounded in a reference document.")
    parser.add_argument("reference", type=Path, help="Path to the reference text")
    parser.add_argument("answer", type=Path, help="Path to the AI answer text")
    args = parser.parse_args()
    result = {"verdicts": check(args.reference.read_text(), args.answer.read_text())}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
