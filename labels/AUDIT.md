# Checking the grader against a person

The grader is rules over answer aliases, so it can miss a right answer worded in a way the aliases don't cover, or pass a reply it shouldn't. Two checks on the test-split replies of the six models in `results/test/`:

## 1. Random sample, grader verdict hidden

`grounded-eval label-sheet results/test/*.jsonl --n 60 --seed 1` drew 60 replies, 20 from each grader outcome, and wrote them out without the grader's verdict. I labelled each one by meaning (correct, abstain or wrong). The filled sheet is `test_sample_60.csv`; `grounded-eval agreement labels/test_sample_60.csv results/test/*.jsonl` gives:

- Agreement 60/60 (95% Wilson interval 94% to 100%), Cohen's kappa 1.00. See `AGREEMENT.txt`.

Most replies in a random sample are easy to grade, so this check alone says little about the hard cases.

## 2. The 18 riskiest replies

To look for the grader's mistakes where they are most likely, I pulled every test reply (720 in all) that falls in one of these groups and read each one:

- graded **wrong** although the reply contains an accepted alias (possible missed right answers): 6 replies;
- graded **correct** with a reply longer than 8 words (possible lucky alias matches): 11 replies;
- graded **correct** on a false-premise question (the loosest rule): 1 reply.

I agree with the grader on all 18. Five of the six "wrong with an alias" replies answer only half of a two-part question ("Power Extender Kit" without saying whether it must be bought; "Halden Plus Premium" without the price), and the sixth gives the wrong price ("Premium, $7.99"). One call is close: for "What should I install, and do I have to buy it separately?", Mistral answered "Yes, install the Power Extender Kit, and it came in the box." The opening "Yes" contradicts the rest; the grader and I both count it correct because it says the kit is included.

## Limits

I wrote the questions, the aliases and the grader, and I did the labelling, so this is not an independent check. A second person labelling `test_sample_60.csv` from scratch would be.
