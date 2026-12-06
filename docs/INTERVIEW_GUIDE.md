# Interview guide

[← Back to README](../README.md)

## 60-second pitch

> "I built a contract review tool. The core is a clause-type classifier trained on CUAD, 510 real commercial contracts where lawyers highlighted 41 kinds of clauses. I turned CUAD's highlights into a paragraph-level, multi-label dataset, trained a TF-IDF plus logistic-regression model per clause type, and tuned one threshold per type on held-out contracts. On 102 contracts it never saw, it beats the keyword rules the project used before on every clause type both cover: governing law goes from F1 0.19 to 0.91, liability caps from 0.42 to 0.69. A rule playbook then scores the risk of each clause and writes a redlined Word document. I kept rules only where CUAD has no labels, and every clause says whether the model or a rule decided."

**Numbers to remember:** 510 contracts, 408 train / 102 test, 36 clause types, 58,963 training paragraphs. Micro-F1 0.57, macro-F1 0.52. Governing law 0.91, anti-assignment 0.74, liability caps 0.69. 0.07 ms per clause, 5 MB model, ~4.5 min to train on a CPU.

## Design choices

**Why turn CUAD into paragraph classification instead of span extraction?**
The product question is "which clauses in this contract are about liability, termination, IP…?", which is per paragraph. Span extraction (CUAD's original QA format) is harder and needs a transformer; classification gives a strong, cheap baseline first.

**How are labels made?**
Each contract is split into paragraphs. A paragraph gets a clause type when a lawyer-highlighted span of that type overlaps it (all of a short span, or at least 20 characters of a long one). A paragraph can have several types.

**Why drop 5 of the 41 CUAD types?**
Document name, parties, agreement date, effective date and expiration date are facts to extract, not clauses to classify.

**Why TF-IDF + logistic regression?**
It's the baseline to beat: fast, cheap, private, and explainable (you can list the words that push a paragraph towards "Non-Compete"). Word bigrams catch phrases like "governed by" and "not assign". I compared feature counts and regularisation on validation contracts; results were flat (macro-F1 0.56 to 0.58), so I kept the simple setting.

**Why per-type thresholds?**
Class imbalance: 682 training paragraphs for license grants and 26 for price restrictions. Thresholds were chosen to maximise F1 on 80 held-out training contracts.

**Why store the model as arrays, not a pickle?**
Loading a pickle can execute code, and pickles break across scikit-learn versions. The model is a vocabulary, IDF weights, a weight matrix (float16) and thresholds, which is 5 MB and loads with NumPy.

**Why keep keyword rules at all?**
CUAD has no labels for indemnification, confidentiality or warranty disclaimers. I tested adding the rules back as a fallback for the other types too: it lowered F1 on every one (e.g. governing law 0.91 → 0.29), so rules only cover the three uncovered types.

## Questions to expect

- **How would you improve F1?** Fine-tune a legal transformer (Legal-BERT, DeBERTa) on the same split; add context from the section heading; get more examples for rare types.
- **How do you know the test set is clean?** CUAD's official split separates whole contracts, and thresholds were tuned only on training contracts.
- **What does a mistake cost?** A missed clause (false negative) is worse for a reviewer than an extra flag, so in production I'd tune thresholds for recall on high-risk types like uncapped liability.
- **Is the risk score validated?** No. The playbook rules that decide CRITICAL/HIGH are hand-written and not checked against lawyer judgements; that's the next thing to measure.

## Limitations

- Micro-F1 0.57: useful for triage, not a replacement for a lawyer.
- Rare clause types (few training examples) are unreliable.
- Contracts with unusual layouts may be split into clauses badly.
