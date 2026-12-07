# Grounded Checker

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
- `contradicted`: when the score is at least 40%, the evidence is missing a number in the claim, has a conflicting negation, or uses an opposing policy term such as `free` versus `paid`.
- Contradiction checks are deliberately skipped below the partial threshold, because weakly related evidence is not reliable enough to contradict a claim.

Text is lowercased, common stopwords are removed, and a deliberately light suffix normalization is applied. The thresholds are named constants in `checker.py` so they are easy to inspect and change.

## Examples

The examples use an invented returns policy and cover supported, unsupported, mixed, and contradicted answers. The tests load these files directly and verify their expected verdicts. A claim may omit a detail from the evidence: for example, “Customers may return unused items” is supported by the sentence that also specifies 30 days.

## Known limitations

This is a lexical baseline, not a natural-language inference system. It can miss paraphrases such as “money back” versus “refund,” and it can produce false positives when the same words have a different relationship. For example, “Unused items can be returned within 30 days for free” may be scored as supported because the invented phrase is diluted by the matching words. Claim splitting handles common short sentences but is not a full grammar parser. It also does not flag every required fact omitted from an answer. The `cannot return used items` versus `may return unused items` case uses a narrow compatibility rule; more complex negation still needs a real entailment model.

An empty answer intentionally returns an empty `verdicts` list because there are no claims to evaluate.

With more time, I would add a small labelled evaluation set and compare this baseline with a local entailment model, measuring false supports and false contradictions before changing the decision rule.
