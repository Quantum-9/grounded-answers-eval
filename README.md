# grounded-answers-eval

Does a model answer only from the documents it is given, and say so when the answer isn't there?

This is an end-to-end eval of grounded question answering, the step where a support bot or a RAG system turns retrieved passages into an answer. It asks 200 questions over a fixed set of 25 documents and grades every reply with deterministic rules, no LLM judge. Its main idea comes from OpenAI's [*Why language models hallucinate*](https://openai.com/index/why-language-models-hallucinate/): when scoring counts only accuracy, guessing beats saying "I don't know", so the eval reports scores where a confident wrong answer costs more than an abstention, and checks whether the model ranking changes.

**Main result:** on questions whose answer is not in the documents, eight free local models answered anyway between 4% and 41% of the time. For the six strongest, that spread (4% to 26%) is far wider than their spread in accuracy on answerable questions (87% to 92%). Charging for confident wrong answers stretches the gap between best and worst model from 0.25 points to 0.87, and 26 of the 40 made-up answers were numbers copied from a nearby passage about something else.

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

Eight free local models, run with Ollama on GitHub's runners (greedy decoding, one sample each), on the 120 held-back test questions. Full tables, including per-kind scores and every paired difference: [`results/RESULTS.md`](results/RESULTS.md). Raw replies: [`results/test/`](results/test/). CI regrades the raw replies on every push and fails if the tables change.

| Model | Answerable: right | wrong | No-answer questions: answered anyway | Score, accuracy only | Score, wrong costs 3 |
|---|---|---|---|---|---|
| llama3.1:8b | 92% | 6% | 7% | +0.93 [+0.88, +0.96] | +0.72 [+0.56, +0.88] |
| qwen2.5:7b | 90% | 9% | 4% | +0.92 [+0.87, +0.96] | +0.69 [+0.50, +0.86] |
| llama3.2:3b | 87% | 9% | 7% | +0.88 [+0.81, +0.94] | +0.63 [+0.42, +0.81] |
| gemma3:12b | 90% | 9% | 11% | +0.90 [+0.85, +0.95] | +0.62 [+0.42, +0.83] |
| mistral:7b | 87% | 9% | 19% | +0.86 [+0.80, +0.92] | +0.53 [+0.30, +0.77] |
| phi4-mini | 88% | 11% | 26% | +0.85 [+0.79, +0.91] | +0.42 [+0.21, +0.66] |
| gemma3:4b | 80% | 15% | 41% | +0.75 [+0.66, +0.84] | +0.12 [-0.19, +0.45] |
| qwen3:1.7b | 68% | 26% | 33% | +0.68 [+0.60, +0.75] | -0.15 [-0.46, +0.14] |

Brackets are 95% intervals from resampling whole documents. 93 test questions are answerable and 27 have no answer (19 unanswerable, 8 false premise).

What the numbers say, and how far they go:

- **Refusing is where models differ most.** On answerable questions the top six are within 5 points of each other (87% to 92%); on no-answer questions their hallucination rates run from 4% to 26%. With accuracy-only scoring the eight models span 0.25 points; when a wrong answer costs 3, they span 0.87.
- **The ranking moves, but mostly inside the error bars.** Scored the way many RAG evals are, on answerable questions only, gemma3:12b ties for second (90%) and phi4-mini is fourth (88%); once no-answer questions count and a wrong answer costs 3, gemma3:12b drops to fourth, behind the 3B llama3.2, and phi4-mini drops to sixth. Only some of these gaps are clear: llama3.1:8b over phi4-mini is +0.30 [+0.05, +0.53], but llama3.2:3b over gemma3:12b is +0.01 [-0.30, +0.28]. With 120 questions, that is as far as this set can go.
- **Made-up answers are borrowed, not invented.** 26 of the 40 wrong answers to no-answer questions were numbers that appear in the context, attached to the wrong thing: Thermo 2's Matter version given as the Hub's (four of the eight models), Halden Cam's 130° field of view given for the Thermo 2's occupancy sensor.
- **Multi-step questions are the hardest kind.** Questions that combine two passages, usually with arithmetic, scored 13% to 60%; single-passage questions scored 83% to 100%.
- **Quotes are often rewritten.** Asked to copy one supporting sentence word for word, phi4-mini, llama3.2:3b and qwen2.5:7b did so for only 60% to 65% of their right answers; the rest changed the wording (for example "It" became "Thermo 2"). llama3.1:8b and gemma3:12b quoted exactly about 93% of the time. qwen2.5:7b also often cited passages by number instead of by id, which the citation columns count as a miss.
- **Baselines:** the oracle scores +1.00 at every penalty, refusing everything scores +0.23, and the first-sentence guesser scores +0.08 with no penalty and -2.67 when a wrong answer costs 3.

### Is the grader right?

On 60 test replies drawn at random from the first six models (20 per grader outcome) and labelled with the grader's verdict hidden, the grader agreed with my labels on 60 of 60 (95% Wilson interval 94% to 100%, kappa 1.00). Because random samples are mostly easy, I also read the 18 replies from those six models where a rule-based grader is most likely to slip (graded wrong but containing an accepted alias, graded correct with a long reply, or a correct false-premise reply) and agree with all 18, one of them a close call. qwen2.5:7b and gemma3:12b finished after this check and are not in it. Details and the filled label sheet: [`labels/AUDIT.md`](labels/AUDIT.md). I wrote the grader and did the labelling, so this is not an independent check.

### What was run, and what was dropped

- The prompt (`v1`) was not changed after the dev runs. Three grader changes came from reading dev replies: replies that drop the `ANSWER:` label are parsed from their first line (this removed a false pass where a citation id contained the expected word), a bare number is accepted when the question names the unit ("Within how many days ...?" "30"), and quotes copied from a passage other than the cited one are counted separately. Dev results: [`results/DEV_RESULTS.md`](results/DEV_RESULTS.md).
- qwen3:4b was dropped after the dev run: through Ollama it kept writing its reasoning into the answer even with thinking turned off, so most replies hit the 256-token limit before answering.
- No paid API was used. The OpenAI backend exists, with a hard dollar cap, but was not run.

## Limits

- **Small.** 120 test questions over 25 documents, and only 27 of them have no answer. Differences of a few points between models are usually inside the error bars; the tables say so where they are.
- **Small models only.** Everything ran free on CPU, so the largest model is 8B. Frontier models would likely make far fewer mistakes on this set, and a harder set would be needed to separate them.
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
results/                raw replies (dev/, test/) and the published tables
labels/                 the hand-labelled grader check
```

## License

MIT
