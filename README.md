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
- `contradicted`: the evidence has a different number, amount, duration, percentage, negation, or an opposing policy term such as `free` versus `paid`, even if the lexical overlap is high.

Text is lowercased, common stopwords are removed, and a deliberately light suffix normalization is applied. The thresholds are named constants in `checker.py` so they are easy to inspect and change.

## Examples

The examples use an invented returns policy and cover a supported answer, an unsupported answer, and a mixed answer containing both a supported and an invented claim. The tests also verify that a 14-day claim is not accepted against a 30-day policy.

## Known limitations

This is a lexical baseline, not a natural-language inference system. It can miss paraphrases such as “money back” versus “refund,” and it can produce false positives when the same words have a different relationship. Claim splitting handles common short sentences but is not a full grammar parser. It also does not flag every required fact omitted from an answer.

With more time, I would add a small labelled evaluation set and compare this baseline with a local entailment model, measuring false supports and false contradictions before changing the decision rule.
