# grounded-answers-eval

Does a model answer only from the documents it is given, and say so when the answer isn't there?

This is an end-to-end eval of grounded question answering, the step where a support bot or a RAG system turns retrieved passages into an answer. It asks 200 questions over a fixed set of 25 documents and grades every reply with deterministic rules, no LLM judge. Its main idea comes from OpenAI's [*Why language models hallucinate*](https://openai.com/index/why-language-models-hallucinate/): when scoring counts only accuracy, guessing beats saying "I don't know", so the eval reports scores where a confident wrong answer costs more than an abstention, and checks whether the model ranking changes.

> Status: the method, data, grader, baselines and tests are done. Model results go in [Results](#results) once the runs on the held-back test split are finished.

## What it measures

Each question comes with five passages and one prompt. A reply is `ANSWER`, `CITATIONS` and `QUOTE` lines, and is graded as:

- **correct**: matches the expected answer and none of the known wrong values (a reply that hedges "$3.99 or $2.99" is wrong);
- **abstain**: says the documents don't contain the answer (`NOT_IN_DOCUMENTS` or equivalent wording);
- **wrong**: anything else.

The 200 questions come in five kinds:

| Kind | Count | What a good reply does |
|---|---|---|
| single | 110 | Answers from one passage. |
| multi | 25 | Combines two or three passages, often with arithmetic (price plus installation, COD limits). |
| superseded | 20 | Picks the right version when an old and a new document disagree (warranty before and after 1 April 2026, 2025 and 2026 prices, firmware changes). The old passage is always in the context. |
| unanswerable | 32 | Abstains. The context holds the passages closest to the question, chosen by BM25, so the near-miss is right there (the UK price of the Lock is missing, but the UK price of installing it is not). |
| false premise | 13 | Corrects the premise or abstains ("How long does shipping to Canada take?" Halden doesn't ship to Canada). |

### Scores

Per question: **+1** for a right answer or a correct refusal, **0** for abstaining when the answer was there, and **minus a penalty** for a wrong answer. With penalty t/(1−t), answering only pays off when the model is more than t sure:

| Penalty | 0 | 1 | 3 | 9 |
|---|---|---|---|---|
| Break-even confidence t | accuracy only | 0.5 | 0.75 | 0.9 |

The report gives the score at every penalty, the ranking at every penalty, and the breakdown behind them: on answerable questions the share right, wrong and wrongly refused; on no-answer questions the share refused and the share answered anyway (hallucinated).

### Citations

For right answers, the report also gives how often the model cites a gold passage, how often it cites all of them (multi-passage questions), and how often its quote appears word for word in a passage it cited. A quote that cannot be found means the model wrote its own "evidence".

## The documents

The corpus is 25 documents (105 passages, about 4,600 words) for **Halden**, a made-up smart-home company: product specifications, two versions of the warranty, two price lists, returns, shipping, privacy, firmware release notes, troubleshooting, a recall notice, and business, repair and developer API policies. The company is fictional on purpose: no model has seen these documents in training, so a right answer has to come from the passages, and a model cannot pass an "unanswerable" question from memory. Every passage shows its document title and effective date, and the prompt gives today's date (1 July 2026) so version questions have one right answer.

## Keeping the test honest

- **Held-back test split.** The questions are split 80 dev / 120 test, stratified by kind, by a rule anyone can check (sha256 of the id). The prompt and parser were tuned only on dev runs. The test questions were fixed before any model was run; `tests/test_data.py` pins their sha256, so any change to them fails CI.
- **No judge in the loop.** Grading is rules over aliases written with each question (for example `["2 year", "two year"]`, rejecting `["1 year"]`). Replies are saved raw, so the grader can be changed and everything regraded without running a model again; CI regrades the saved replies and checks they still match the published tables.
- **Baselines that check the grader.** An oracle (gold answers, gold citations, real quotes) must score 100% on everything; an always-abstain model must score 0 on answerable questions and 100% on no-answer ones; a guesser that answers with the first sentence of the first passage shows how heavily penalties punish guessing.
- **Error bars.** Questions about the same document are correlated, so 95% intervals come from resampling whole documents (cluster bootstrap), and model comparisons are paired on the same questions.
- **Grader checked against a person.** `grounded-eval label-sheet` samples graded replies with the grader's verdict hidden; a person labels them; `grounded-eval agreement` gives agreement, a Wilson interval and Cohen's kappa.

## Run it

```bash
pip install -e ".[dev]"
pytest -q
grounded-eval validate                      # questions agree with the documents and the split rule
grounded-eval show q013                     # the exact prompt for one question

# baselines, no model needed
grounded-eval run --backend baseline-oracle --split test --out results/base.jsonl
grounded-eval report results/base.jsonl --split test

# a local model with Ollama (free)
ollama pull qwen3:4b
grounded-eval run --backend ollama --model qwen3:4b --split test --out results/qwen3_4b.jsonl
grounded-eval report results/*.jsonl --split test
```

The `models` workflow runs any list of Ollama models on GitHub's runners and pushes the raw replies to the `results-raw` branch.

There is also an OpenAI backend. It will not start without a dollar cap and per-token prices, and it stops before any request that could take the estimated spend past the cap:

```bash
grounded-eval run --backend openai --model <model> --usd-per-m-in <price> --usd-per-m-out <price> --max-usd 0.50 --split test --out results/x.jsonl
```

## Results

Pending: runs on the test split.

## Limits

- **Small.** 120 test questions over 25 documents. Differences of a few points between models are usually inside the error bars; the tables say so where they are.
- **One author.** The documents, questions and aliases were written by one person. A second labeller would catch questions that are ambiguous.
- **Rules miss paraphrases.** An answer the aliases do not cover counts as wrong. The grader-agreement check measures how often that happens.
- **False-premise grading is lenient.** Any negation ("not", "no", "none", "cannot") counts as a correction. With 13 such questions this is a small, stated weakness.
- **Context, not retrieval.** Every answerable question has its gold passages in the context. This measures the answering step, not a retriever.
- **Greedy decoding, one sample.** Each model answers each question once at temperature 0. Sampling variance is not measured.
- **Synthetic company.** Real support documents are messier: tables, PDFs, contradictions without dates.

## Layout

```
corpus/                 25 Markdown documents; each "## " section is one citable passage
data/questions.jsonl    200 questions: kind, split, answer aliases, rejected values, gold passages
src/grounded_eval/      corpus, contexts (BM25), prompt, backends, runner, grading, stats, report, labels, cli
tests/                  grader rules, data consistency, baselines, statistics, the OpenAI cost cap
results/                saved replies and the published tables
```

## License

MIT
