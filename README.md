<div align="center">

# 📜 Contract Risk Redlining

**Reads a commercial contract, finds each clause type with a model trained on 510 lawyer-labelled contracts, scores the risk against a negotiation playbook, and writes a redlined Word document.**

[![CI](https://github.com/kushagragupta-23/contract-risk-redlining-intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/kushagragupta-23/contract-risk-redlining-intelligence/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3b82f6.svg?logo=python&logoColor=white)](https://python.org)
[![Dataset: CUAD](https://img.shields.io/badge/Dataset-CUAD%20v1-7c3aed.svg)](https://www.atticusprojectai.org/cuad)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn-f7931e.svg?logo=scikitlearn&logoColor=white)](https://scikit-learn.org)

**[Demo](#demo)** · **[Results](#results)** · **[How it works](#how-it-works)** · **[Quick start](#quick-start)** · **[Interview Q&A](#interview-corner)** · [Full evaluation](results/cuad_clause_eval.md) · [Interview guide](docs/INTERVIEW_GUIDE.md)

</div>

<a id="demo"></a>
<p align="center"><img src="assets/demo.gif" alt="Demo: pick a sample agreement, audit it, and scroll through the grade, missing protections and suggested redlines" width="900"></p>

## In 30 seconds

- **Problem.** Lawyers spend hours finding the risky clauses in a contract: uncapped liability, one-sided termination, non-competes, IP assignment.
- **Approach.** A machine-learning model trained on **CUAD** (510 real contracts where lawyers highlighted 41 clause types) tags every clause with its type and a real probability. A rule playbook then rates each clause, suggests a redline, and the app exports a marked-up `.docx`.
- **Proof.** Measured on **102 contracts the model never saw**, against the lawyers' labels.
- **Honest result.** The model beats the old keyword rules on every clause type both cover, for example **governing law F1 0.19 → 0.91**. Across all 36 types it reaches micro-F1 **0.57**. Rare clause types are still weak, and that is shown, not hidden.

## Results

![Keyword rules vs trained model, F1 per clause type on 102 unseen contracts: governing law 0.19 to 0.91, liability caps 0.42 to 0.69, non-compete 0.12 to 0.59, termination 0.08 to 0.52, IP ownership 0.07 to 0.47](assets/results.png)


F1 on 102 unseen CUAD contracts (higher is better). Same paragraphs, same lawyer labels.

| Clause type | Test paragraphs | Keyword rules | Trained model |
|---|---|---|---|
| Limitation Of Liability | 112 | 0.42 | **0.69** |
| Governing Law | 90 | 0.19 | **0.91** |
| Termination | 42 | 0.08 | **0.52** |
| Intellectual Property | 71 | 0.07 | **0.47** |
| Non Solicitation | 80 | 0.12 | **0.59** |

<details>
<summary><b>Why were the keyword rules so bad?</b></summary>

The rule for governing law fired on any paragraph containing "jurisdiction", "venue" or "arbitration", so 89% of its hits were wrong. The termination rule fired on the word "termination", which appears all over a contract. Every rule match was also reported with a made-up confidence of 0.96. The model learns which words actually separate clause types from lawyer labels, and its confidence is a real probability.
</details>

<details>
<summary><b>All 36 clause types: precision, recall, F1</b></summary>

Micro F1 **0.570** · Macro F1 **0.516** · 11,801 test paragraphs from 102 contracts.

| Clause type | Precision | Recall | F1 | Test paragraphs |
|---|---|---|---|---|
| Governing Law | 0.88 | 0.93 | 0.91 | 90 |
| Renewal Term | 0.75 | 0.80 | 0.77 | 30 |
| Source Code Escrow | 0.83 | 0.71 | 0.77 | 7 |
| Anti-Assignment | 0.80 | 0.69 | 0.74 | 118 |
| Notice Period To Terminate Renewal | 0.80 | 0.67 | 0.73 | 18 |
| License Grant | 0.79 | 0.64 | 0.71 | 144 |
| Cap On Liability | 0.78 | 0.62 | 0.69 | 112 |
| Irrevocable Or Perpetual License | 0.71 | 0.62 | 0.67 | 24 |
| Covenant Not To Sue | 0.56 | 0.74 | 0.64 | 43 |
| Audit Rights | 0.80 | 0.53 | 0.64 | 85 |
| Insurance | 0.50 | 0.86 | 0.63 | 81 |
| Warranty Duration | 0.82 | 0.47 | 0.60 | 19 |
| Non-Compete | 0.46 | 0.76 | 0.58 | 59 |
| Uncapped Liability | 0.48 | 0.69 | 0.56 | 16 |
| Non-Transferable License | 0.76 | 0.42 | 0.54 | 45 |
| Revenue/Profit Sharing | 0.52 | 0.56 | 0.54 | 102 |
| Liquidated Damages | 0.57 | 0.48 | 0.52 | 25 |
| Rofr/Rofo/Rofn | 0.43 | 0.66 | 0.52 | 53 |
| Termination For Convenience | 0.39 | 0.76 | 0.52 | 42 |
| No-Solicit Of Employees | 0.39 | 0.74 | 0.51 | 19 |
| Joint Ip Ownership | 0.38 | 0.75 | 0.50 | 12 |
| Most Favored Nation | 0.40 | 0.67 | 0.50 | 3 |
| Exclusivity | 0.41 | 0.61 | 0.49 | 74 |
| Affiliate License-Licensor | 0.35 | 0.77 | 0.48 | 22 |
| Ip Ownership Assignment | 0.74 | 0.32 | 0.45 | 62 |
| Third Party Beneficiary | 0.38 | 0.50 | 0.43 | 10 |
| Change Of Control | 0.38 | 0.45 | 0.41 | 60 |
| Affiliate License-Licensee | 0.46 | 0.35 | 0.40 | 31 |
| Competitive Restriction Exception | 0.27 | 0.61 | 0.38 | 28 |
| No-Solicit Of Customers | 0.26 | 0.64 | 0.38 | 14 |
| Minimum Commitment | 0.58 | 0.27 | 0.37 | 92 |
| Post-Termination Services | 0.33 | 0.38 | 0.35 | 71 |
| Volume Restriction | 0.26 | 0.48 | 0.34 | 29 |
| Unlimited/All-You-Can-Eat-License | 1.00 | 0.10 | 0.18 | 10 |
| Non-Disparagement | 0.50 | 0.09 | 0.15 | 11 |
| Price Restrictions | 0.00 | 0.00 | 0.00 | 0 |

Strongest: governing law, renewal terms, anti-assignment, license grants. Weakest: types with very few examples (non-disparagement, price restrictions, "all-you-can-eat" licenses).
</details>

## How it works

![Architecture: CUAD training pipeline, clause-type model, playbook scoring, redlined report, evaluation](assets/architecture.png)

<details>
<summary><b>Click for the step-by-step flow (interactive diagram)</b></summary>

```mermaid
flowchart LR
    subgraph Training ["Training (offline)"]
        C["CUAD: 510 contracts<br/>lawyer highlights"] --> S["Split into paragraphs<br/>+ labels"]
        S --> M["TF-IDF + logistic regression<br/>one per clause type"]
        M --> T["Thresholds tuned on<br/>held-out contracts"]
    end
    subgraph Review ["Reviewing a contract (online)"]
        D["Contract<br/>.docx / .pdf / .txt"] --> X["Clause splitter"]
        X --> Y{"Clause-type model<br/>36 types + probability"}
        Y -->|"type CUAD doesn't cover"| R["Keyword rule"]
        Y --> P["Playbook risk scoring"]
        R --> P
        P --> O["Grade A-F, redlines,<br/>.docx export"]
    end
    T -.->|"models/ (5 MB)"| Y
```
</details>

![Clause-by-clause review: each clause shows its type, who decided (model or rule), the confidence and the CUAD label](assets/ss-clause-review.png)

## Quick start

```bash
git clone https://github.com/kushagragupta-23/contract-risk-redlining-intelligence && cd contract-risk-redlining-intelligence
pip install -r requirements.txt
python run.py      # dashboard at http://127.0.0.1:8002 (API docs at /docs)
```

<details>
<summary><b>More commands: tests and retraining</b></summary>

```bash
pytest                          # 26 tests, including the shipped model and its published scores
python -m ml.train_clause_model # retrain on CUAD (downloads 18 MB once, ~5 min on a CPU)
```
</details>

![Dashboard: a contract audited with a grade, missing protections and suggested redlines](assets/ss-dashboard.png)

## Interview corner

<details><summary><b>Why a classical model (TF-IDF + logistic regression) and not a large language model?</b></summary>

It is the baseline every other choice has to beat. It trains in about 4.5 minutes on a laptop, runs in 0.07 ms per clause, is free, keeps contracts private, and its weights can be inspected word by word. CUAD's own paper reports that even large fine-tuned transformers find this task hard; the next step is to compare a small transformer or an LLM against these exact numbers.
</details>

<details><summary><b>How did you avoid fooling yourself on the test set?</b></summary>

The official CUAD split keeps whole contracts apart (408 train, 102 test), so no contract leaks between them. Thresholds were tuned on 80 training contracts held out from fitting. The test set was used once, at the end, and the numbers in this README come from that single run.
</details>

<details><summary><b>Why one threshold per clause type?</b></summary>

The types are very unbalanced: 682 training paragraphs for license grants, 26 for price restrictions. One global cut-off would ignore rare types or flood common ones. Tuning per type for F1 on held-out contracts fixed that.
</details>

<details><summary><b>Why are rules still in the code?</b></summary>

CUAD has no labels for indemnification, confidentiality or warranty disclaimers, so there is no data to train on. For those three, the old rules still apply, and every clause says whether the model or a rule decided.
</details>

More questions, a 60-second pitch and the limitations: **[docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md)**.

## API and project structure

<details>
<summary><b>API endpoints</b></summary>

| Method | Endpoint | What it does |
|---|---|---|
| `POST` | `/api/v1/analyze` | Audit contract text or a sample: per-clause type, model confidence, CUAD labels, risk, redlines |
| `POST` | `/api/v1/upload-contract` | Same for an uploaded `.docx`, `.pdf` or `.txt` |
| `GET` | `/api/v1/export-docx/{contract_id}` | Download the redlined Word document |
| `GET` | `/api/v1/playbook/profiles` | Negotiation postures: vendor balanced, buyer defensive, healthcare |
| `POST` | `/api/v1/playbook/custom-rule` | Add a rule to the active playbook |
| `GET` | `/api/v1/health` | Status |
</details>

<details>
<summary><b>Where the code lives</b></summary>

```
ml/cuad_dataset.py              download CUAD (SHA-256 checked), split into paragraphs, label them
ml/train_clause_model.py        train, tune thresholds, evaluate vs rules, write models/ and results/
backend/engine/cuad_model.py    load the model (plain arrays, no pickle) and predict
backend/engine/clause_classifier.py  clause splitter; model first, rules only for uncovered types
backend/engine/redliner.py      playbook scoring, redlines, grade
backend/engine/*                missing-clause scanner, exposure calculator, defined terms, .docx export
results/cuad_clause_eval.md     full evaluation report
tests/                          26 tests (CI on every push)
```
</details>

## Built with

`Python` · `scikit-learn` · `NumPy` · `CUAD` · `FastAPI` · `Gradio` · `python-docx` · `pypdf` · `pytest` · `ruff` · `GitHub Actions`

## Limitations and next steps

- Micro-F1 0.57 leaves room: a fine-tuned legal transformer (e.g. Legal-BERT) is the next experiment, measured on the same split.
- Rare clause types (fewer than ~50 training paragraphs) are unreliable.
- The playbook risk rules are hand-written; they decide CRITICAL/HIGH and have not been validated against lawyer judgements.
- Indemnification, confidentiality and warranty disclaimers have no CUAD labels, so they still rely on keyword rules.

## License

MIT © [Kushagra Gupta](https://github.com/kushagragupta-23). CUAD v1 is © The Atticus Project, CC BY 4.0 (downloaded at training time; the trained weights are included).

## More projects by Kushagra

| Project | What it shows |
|---|---|
| [RAG assistant with access control](https://github.com/kushagragupta-23/rag-assistant-golden-dataset) | Hybrid search (BM25 + embeddings), Qdrant, a corrective agent, 10,570-question benchmark |
| [Contract risk redlining](https://github.com/kushagragupta-23/contract-risk-redlining-intelligence) | Clause classifier trained on 510 lawyer-labelled contracts (CUAD), honest F1 vs rules |
| [AML fraud sentinel](https://github.com/kushagragupta-23/realtime-aml-fraud-sentinel) | Fraud models on 203,769 real Bitcoin transactions, time-based split, concept drift |
