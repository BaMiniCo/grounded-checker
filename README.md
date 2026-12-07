# Grounded Checker

Requires Python 3.8 or newer.

A small, deterministic checker that reports whether each claim in an AI answer is supported by a reference document.

## Run it

From this directory:

```bash
python3 -m unittest -v
python3 checker.py examples/reference.txt examples/partial.txt
```

The CLI prints JSON. Each verdict includes the original claim, a verdict, a lexical-overlap score, and the best matching evidence sentence.

## Verdict rules

- `supported`: at least 75% of the claim's normalized content words occur in the best evidence sentence.
- `partial`: 40–74% overlap.
- `unsupported`: less than 40% overlap or no comparable content words.
- `contradicted`: when the score is at least 40%, the evidence is missing a `(number, unit)` pair in the claim, has a conflicting negation, or uses an opposing policy term such as `free` versus `paid`.
- Contradiction checks are deliberately skipped below the partial threshold, because weakly related evidence is not reliable enough to contradict a claim.

Text is lowercased, common stopwords are removed, and a deliberately light suffix normalization is applied. Number-unit pairs normalize singular and plural units, so `30 day` and `30 days` match. The thresholds are named constants in `checker.py` so they are easy to inspect and change.

## Examples

The examples use an invented returns policy and cover supported, unsupported, mixed, and contradicted answers. The tests load these files directly and verify their expected verdicts. A claim may omit a detail from the evidence: for example, “Customers may return unused items” is supported by the sentence that also specifies 30 days.

## Known limitations

This is a lexical baseline, not a natural-language inference system. It can miss paraphrases such as “money back” versus “refund,” and it can produce false positives when the same words have a different relationship. For example, “Unused items can be returned within 30 days for free” may be scored as supported because the invented phrase is diluted by the matching words. It also produces a known false contradiction for “Customers cannot return used items” against a policy allowing only unused items. Claim splitting handles common short sentences but is not a full grammar parser. It also does not flag every required fact omitted from an answer.

More importantly, written numbers such as “within fourteen days” are not parsed, so they can create a dangerous false support against “30 days.” Other known false contradictions are “a 30-day window” because the hyphen form is not parsed as a unit, “15 dollars” versus “$15” because currency words and symbols are not unified, and “5 days” versus “5 business days” because an intervening word hides the unit. With more time, I would add a small word-to-number map and extend the number-unit parser to handle these forms.

An empty answer intentionally returns an empty `verdicts` list because there are no claims to evaluate.

With more time, I would add a small labelled evaluation set and compare this baseline with a local entailment model, measuring false supports and false contradictions before changing the decision rule.
