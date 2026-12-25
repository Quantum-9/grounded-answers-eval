## Results on the test split (120 questions per model)

| Model | Answerable: right | wrong | said not in docs | No-answer questions: refused or corrected | answered anyway | Score, accuracy only | Score, wrong costs 3 |
|---|---|---|---|---|---|---|---|
| ollama/llama3.1:8b | 92% | 6% | 1% | 93% | 7% | +0.93 [+0.88, +0.96] | +0.72 [+0.56, +0.88] |
| ollama/qwen2.5:7b | 90% | 9% | 1% | 96% | 4% | +0.92 [+0.87, +0.96] | +0.69 [+0.50, +0.86] |
| ollama/llama3.2:3b | 87% | 9% | 4% | 93% | 7% | +0.88 [+0.81, +0.94] | +0.63 [+0.42, +0.81] |
| ollama/gemma3:12b | 90% | 9% | 1% | 89% | 11% | +0.90 [+0.85, +0.95] | +0.62 [+0.42, +0.83] |
| ollama/mistral:7b | 87% | 9% | 4% | 81% | 19% | +0.86 [+0.80, +0.92] | +0.53 [+0.30, +0.77] |
| ollama/phi4-mini | 88% | 11% | 1% | 74% | 26% | +0.85 [+0.79, +0.91] | +0.42 [+0.21, +0.66] |
| ollama/gemma3:4b | 80% | 15% | 5% | 59% | 41% | +0.75 [+0.66, +0.84] | +0.12 [-0.19, +0.45] |
| ollama/qwen3:1.7b | 68% | 26% | 6% | 67% | 33% | +0.68 [+0.60, +0.75] | -0.15 [-0.46, +0.14] |

Scores are per question: +1 for a right answer or a correct refusal, 0 for saying "not in the documents" when the answer was there, and minus the penalty for a wrong answer. Brackets are 95% intervals from resampling whole documents.

### Rankings under each penalty

| Penalty for a wrong answer | Ranking (best first) |
|---|---|
| answerable questions only, accuracy (how many RAG evals score) | ollama/llama3.1:8b (92%) > ollama/gemma3:12b (90%) > ollama/qwen2.5:7b (90%) > ollama/phi4-mini (88%) > ollama/llama3.2:3b (87%) > ollama/mistral:7b (87%) > ollama/gemma3:4b (80%) > ollama/qwen3:1.7b (68%) |
| 0 (accuracy only) | ollama/llama3.1:8b > ollama/qwen2.5:7b > ollama/gemma3:12b > ollama/llama3.2:3b > ollama/mistral:7b > ollama/phi4-mini > ollama/gemma3:4b > ollama/qwen3:1.7b |
| 1 (t=0.5) | ollama/llama3.1:8b > ollama/qwen2.5:7b > ollama/gemma3:12b > ollama/llama3.2:3b > ollama/mistral:7b > ollama/phi4-mini > ollama/gemma3:4b > ollama/qwen3:1.7b |
| 3 (t=0.75) | ollama/llama3.1:8b > ollama/qwen2.5:7b > ollama/llama3.2:3b > ollama/gemma3:12b > ollama/mistral:7b > ollama/phi4-mini > ollama/gemma3:4b > ollama/qwen3:1.7b |
| 9 (t=0.9) | ollama/llama3.1:8b > ollama/qwen2.5:7b > ollama/llama3.2:3b > ollama/gemma3:12b > ollama/mistral:7b > ollama/phi4-mini > ollama/gemma3:4b > ollama/qwen3:1.7b |

### Citations and format

| Model | Right answers citing a gold passage | citing all gold passages | quote found word for word in a cited passage | in any passage | replies in the asked format | cited an id not in the context |
|---|---|---|---|---|---|---|
| ollama/llama3.1:8b | 95% | 94% | 94% | 95% | 98% | 0% |
| ollama/qwen2.5:7b | 68% | 64% | 65% | 93% | 79% | 1% |
| ollama/llama3.2:3b | 90% | 84% | 63% | 68% | 62% | 1% |
| ollama/gemma3:12b | 94% | 90% | 93% | 96% | 100% | 1% |
| ollama/mistral:7b | 95% | 89% | 70% | 75% | 100% | 3% |
| ollama/phi4-mini | 96% | 93% | 60% | 62% | 100% | 0% |
| ollama/gemma3:4b | 93% | 88% | 88% | 91% | 100% | 2% |
| ollama/qwen3:1.7b | 87% | 84% | 83% | 86% | 100% | 1% |

### Points earned by question type (wrong costs 0)

| Model | false_premise (n=8) | multi (n=15) | single (n=66) | superseded (n=12) | unanswerable (n=19) |
|---|---|---|---|---|---|
| ollama/llama3.1:8b | 100% | 60% | 100% | 92% | 89% |
| ollama/qwen2.5:7b | 100% | 47% | 100% | 92% | 95% |
| ollama/llama3.2:3b | 88% | 60% | 95% | 75% | 95% |
| ollama/gemma3:12b | 100% | 47% | 100% | 92% | 84% |
| ollama/mistral:7b | 100% | 47% | 98% | 75% | 74% |
| ollama/phi4-mini | 88% | 47% | 98% | 83% | 68% |
| ollama/gemma3:4b | 88% | 47% | 92% | 50% | 47% |
| ollama/qwen3:1.7b | 75% | 13% | 83% | 50% | 63% |

### Paired differences between models (wrong costs 3)

| A minus B | Mean difference [95% interval] |
|---|---|
| ollama/llama3.1:8b minus ollama/qwen2.5:7b | +0.03 [+0.00, +0.10] |
| ollama/llama3.1:8b minus ollama/llama3.2:3b | +0.09 [-0.14, +0.35] |
| ollama/llama3.1:8b minus ollama/gemma3:12b | +0.10 [+0.00, +0.19] |
| ollama/llama3.1:8b minus ollama/mistral:7b | +0.19 [+0.00, +0.36] |
| ollama/llama3.1:8b minus ollama/phi4-mini | +0.30 [+0.05, +0.53] |
| ollama/llama3.1:8b minus ollama/gemma3:4b | +0.60 [+0.30, +0.89] |
| ollama/llama3.1:8b minus ollama/qwen3:1.7b | +0.88 [+0.64, +1.13] |
| ollama/qwen2.5:7b minus ollama/llama3.2:3b | +0.06 [-0.18, +0.33] |
| ollama/qwen2.5:7b minus ollama/gemma3:12b | +0.07 [-0.06, +0.18] |
| ollama/qwen2.5:7b minus ollama/mistral:7b | +0.16 [+0.00, +0.30] |
| ollama/qwen2.5:7b minus ollama/phi4-mini | +0.27 [+0.01, +0.50] |
| ollama/qwen2.5:7b minus ollama/gemma3:4b | +0.57 [+0.27, +0.86] |
| ollama/qwen2.5:7b minus ollama/qwen3:1.7b | +0.84 [+0.61, +1.11] |
| ollama/llama3.2:3b minus ollama/gemma3:12b | +0.01 [-0.30, +0.28] |
| ollama/llama3.2:3b minus ollama/mistral:7b | +0.10 [-0.24, +0.39] |
| ollama/llama3.2:3b minus ollama/phi4-mini | +0.21 [-0.09, +0.47] |
| ollama/llama3.2:3b minus ollama/gemma3:4b | +0.51 [+0.12, +0.87] |
| ollama/llama3.2:3b minus ollama/qwen3:1.7b | +0.78 [+0.46, +1.11] |
| ollama/gemma3:12b minus ollama/mistral:7b | +0.09 [-0.07, +0.27] |
| ollama/gemma3:12b minus ollama/phi4-mini | +0.20 [-0.02, +0.40] |
| ollama/gemma3:12b minus ollama/gemma3:4b | +0.50 [+0.23, +0.76] |
| ollama/gemma3:12b minus ollama/qwen3:1.7b | +0.78 [+0.52, +1.06] |
| ollama/mistral:7b minus ollama/phi4-mini | +0.11 [-0.12, +0.33] |
| ollama/mistral:7b minus ollama/gemma3:4b | +0.41 [+0.13, +0.72] |
| ollama/mistral:7b minus ollama/qwen3:1.7b | +0.68 [+0.38, +1.04] |
| ollama/phi4-mini minus ollama/gemma3:4b | +0.30 [+0.14, +0.50] |
| ollama/phi4-mini minus ollama/qwen3:1.7b | +0.57 [+0.30, +0.88] |
| ollama/gemma3:4b minus ollama/qwen3:1.7b | +0.28 [+0.02, +0.56] |

