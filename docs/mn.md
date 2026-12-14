# LinkedIn Post 3: results and lessons

Status: DRAFT, numbers pending eval run (qwen2.5:3b-16k on 10 synthetic test documents).
Fill every [PLACEHOLDER] from eval/reports/ before posting. Do not post with placeholders.

---

I finally ran the evaluation harness on my shipping document project and the numbers
humbled me a little.

Setup: 10 held-out synthetic documents (Bills of Lading, invoices, packing lists, one
deliberately bad scan), processed by the full real pipeline with a 3B model running
locally on my laptop through Ollama.

[CLASSIFICATION_ACCURACY]% of documents classified correctly.
[FIELD_ACCURACY]% field-level accuracy overall.
[GROUNDING_RATE]% of extracted fields could be traced back to their exact position on
the page. The rest got retried or flagged.
[N_FAILED] of 10 documents did not finish within the 30 minute budget on local
inference.

Three things I learned running this:

1. Building the eval harness changed the system, not just my mood. Once I could measure
grounding rate, I found that the 3B model paraphrases the evidence snippets, so the
exact-match grounding check fails even when the value is right. The retry loop then
burns minutes re-extracting fields that were fine. [CONFIRM: did fuzzy matching get
added / is it the main accuracy limiter?]

2. My first eval run reported 0% classification accuracy. The model was classifying
correctly every time, the logs said so. The bug was mine: the pipeline never saved the
document type to the database, so the evaluator read "unknown" for every document. The
eval harness caught a bug the unit tests missed. That is the whole argument for
building one.

3. Local inference is free but not cheap in time. [AVG_LATENCY] per document on a 3B
model, versus roughly a dollar for the whole set on a hosted model. If you value your
evening, the API wins.

Honest takeaway: an AI project without an eval harness is a vibe. You cannot improve
what you cannot measure, and you definitely cannot demo it to a reviewer and claim
numbers you never verified.

Code, eval reports, and methodology in the repo: [REPO_LINK]

#AIEngineering #LLM #Evaluation #Python

---

## Notes for filling in (delete this section before posting)

- Classification accuracy, field accuracy, grounding rate, avg latency: top summary
  table of the eval report.
- [N_FAILED]: count of "Pipeline failed" lines in the run log that are timeouts, plus
  any genuine pipeline failures. The bad-scan document is expected to fail or score
  low; that is a finding, mention it if it did.
- [CONFIRM]: check whether fuzzy snippet matching exists in ground.py. If it does,
  rewrite point 1 to say the fuzzy matcher handles paraphrasing and the remaining
  ungrounded fields are the model genuinely not finding the value.
- Keep the tone plain. If a number is embarrassingly low, keep it in. The post is more
  credible with a real weakness and a fix than with a round 90%.
