## Results on the dev split (80 questions per model)

| Model | Answerable: right | wrong | said not in docs | No-answer questions: refused or corrected | answered anyway | Score, accuracy only | Score, wrong costs 3 |
|---|---|---|---|---|---|---|---|
| ollama/llama3.2:3b | 89% | 8% | 3% | 83% | 17% | +0.88 [+0.80, +0.95] | +0.57 [+0.34, +0.83] |
| ollama/phi4-mini | 90% | 8% | 2% | 78% | 22% | +0.88 [+0.81, +0.95] | +0.54 [+0.26, +0.82] |
| ollama/gemma3:4b | 90% | 10% | 0% | 61% | 39% | +0.84 [+0.76, +0.93] | +0.35 [+0.05, +0.73] |
| ollama/qwen3:1.7b | 81% | 18% | 2% | 61% | 39% | +0.76 [+0.67, +0.87] | +0.09 [-0.23, +0.48] |

Scores are per question: +1 for a right answer or a correct refusal, 0 for saying "not in the documents" when the answer was there, and minus the penalty for a wrong answer. Brackets are 95% intervals from resampling whole documents.

### Rankings under each penalty

| Penalty for a wrong answer | Ranking (best first) |
|---|---|
| answerable questions only, accuracy (how many RAG evals score) | ollama/gemma3:4b (90%) > ollama/phi4-mini (90%) > ollama/llama3.2:3b (89%) > ollama/qwen3:1.7b (81%) |
| 0 (accuracy only) | ollama/llama3.2:3b > ollama/phi4-mini > ollama/gemma3:4b > ollama/qwen3:1.7b |
| 1 (t=0.5) | ollama/llama3.2:3b > ollama/phi4-mini > ollama/gemma3:4b > ollama/qwen3:1.7b |
| 3 (t=0.75) | ollama/llama3.2:3b > ollama/phi4-mini > ollama/gemma3:4b > ollama/qwen3:1.7b |
| 9 (t=0.9) | ollama/llama3.2:3b > ollama/phi4-mini > ollama/gemma3:4b > ollama/qwen3:1.7b |

### Citations and format

| Model | Right answers citing a gold passage | citing all gold passages | quote found word for word in a cited passage | in any passage | replies in the asked format | cited an id not in the context |
|---|---|---|---|---|---|---|
| ollama/llama3.2:3b | 89% | 87% | 56% | 65% | 60% | 1% |
| ollama/phi4-mini | 96% | 93% | 57% | 59% | 100% | 0% |
| ollama/gemma3:4b | 91% | 86% | 84% | 95% | 100% | 1% |
| ollama/qwen3:1.7b | 82% | 74% | 68% | 78% | 100% | 1% |

### Points earned by question type (wrong costs 0)

| Model | false_premise (n=5) | multi (n=10) | single (n=44) | superseded (n=8) | unanswerable (n=13) |
|---|---|---|---|---|---|
| ollama/llama3.2:3b | 80% | 40% | 100% | 88% | 85% |
| ollama/phi4-mini | 100% | 60% | 100% | 75% | 69% |
| ollama/gemma3:4b | 80% | 50% | 100% | 88% | 54% |
| ollama/qwen3:1.7b | 60% | 40% | 93% | 62% | 62% |

### Paired differences between models (wrong costs 3)

| A minus B | Mean difference [95% interval] |
|---|---|
| ollama/llama3.2:3b minus ollama/phi4-mini | +0.04 [-0.17, +0.27] |
| ollama/llama3.2:3b minus ollama/gemma3:4b | +0.23 [-0.03, +0.46] |
| ollama/llama3.2:3b minus ollama/qwen3:1.7b | +0.49 [+0.25, +0.70] |
| ollama/phi4-mini minus ollama/gemma3:4b | +0.19 [-0.06, +0.39] |
| ollama/phi4-mini minus ollama/qwen3:1.7b | +0.45 [+0.21, +0.66] |
| ollama/gemma3:4b minus ollama/qwen3:1.7b | +0.26 [+0.08, +0.48] |

