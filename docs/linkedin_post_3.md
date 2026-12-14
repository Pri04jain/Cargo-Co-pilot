# LinkedIn Post 3: Real results

---

I ran the evaluation harness on my shipping document project. 50 held-out documents,
never touched during prompt development, covering every edge case the pipeline handles.

Model: qwen2.5:3b running locally on my laptop via Ollama. Free, slow, honest.

Results:

Classification accuracy: 94%
Overall field accuracy: 52%
Evidence grounding rate: 44%
Cost: $0.00

By document type:
Bill of Lading: 71% field accuracy
Commercial Invoice: 59% field accuracy
Packing List: 22% field accuracy

The packing list number is not a typo. The model classifies them correctly every time
but cannot reliably extract packing_list_number and total_gross_weight. That is a
prompt engineering problem, not an architecture one. A focused extraction prompt for
packing lists would fix most of it. I know because the same pipeline scores 71% on
Bills of Lading with a document-specific prompt.

Three things the eval taught me:

1. The retry loop earns its complexity. Documents where grounding failed on the first
pass recovered on retry and ended up with usable results. Without the retry loop those
fields would have been flagged as ungrounded and sent for manual review every time.

2. The eval caught a real bug. The pipeline classified every document correctly but the
evaluator reported 0% classification accuracy. The bug: the finalize step never saved
the doc_type back to the database. The eval caught it. Unit tests missed it because
they test nodes individually.

3. Edge cases tell the real story. Clean digital PDFs scored 55%. Documents with
deliberate wrong line-item math scored 62%, because the validator catches those
independently of the LLM. Documents with wrong weight totals scored 22%. The numbers
mean something because the test set was designed to exercise every routing branch.

The honest summary: solid on Bills of Lading, needs a better prompt for packing lists,
and a larger model would improve grounding rate significantly. I know exactly what to
fix because I measured it.

Code, eval methodology, and full report:
https://github.com/Pri04jain/Cargo-Co-pilot

#AIEngineering #LLM #Evaluation #Python
