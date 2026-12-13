# LinkedIn Post 3: Real results

---

I ran the evaluation harness on my shipping document project this week. The numbers
are real and some of them are embarrassing, which is kind of the point.

Setup: 10 held-out synthetic documents (3 Bills of Lading, 4 Commercial Invoices,
3 Packing Lists including one deliberately degraded scan), processed by the full
pipeline with a 3B model running locally on my laptop through Ollama.

Results:

Classification accuracy: 100% (10/10 documents identified correctly)
Overall field accuracy: 56%
Evidence grounding rate: 54%
Average processing time: about 5 minutes per document on local inference

By document type:

Bill of Lading: 83% field accuracy, 61% grounding
Commercial Invoice: 69% field accuracy, 56% grounding
Packing List: 11% field accuracy, 44% grounding

The packing list number is not a typo. The 3B model classifies them correctly but
struggles to extract the actual values, specifically packing_list_number and
total_gross_weight which scored 0% across all three documents. That is a prompt
engineering problem, not an architecture one.

Three things I learned from this run:

1. Building the eval caught a real bug I had not noticed. The pipeline was classifying
every document correctly, the logs said so clearly. But the eval reported 0%
classification accuracy. The bug: the finalize step never saved the doc_type back to
the database, so the evaluator read "unknown" for every document. Unit tests missed it
because they test nodes individually. The eval caught it because it checked the actual
API response end to end.

2. The retry loop is working. The grounding rate on the scan document (a low quality
image with skew and noise) was 50%, which means half the fields could not be matched
back to the page on the first extraction. The retry brought those fields back and
the scan document ended up at 100% field accuracy. That is the best result of the set.

3. A 3B local model is free to run but it is not the right tool for this. Total API
cost: $0.00. Total time for 10 documents: about 50 minutes. On a hosted model this
would cost maybe $0.30 and take under 5 minutes. The eval methodology transfers
directly when I switch models.

What I would fix first: a dedicated packing list extraction prompt. The current prompt
handles all three document types with one template. A focused prompt for packing lists
would almost certainly push that 11% above 60%.

Code and full eval report in the repo:
https://github.com/Pri04jain/Cargo-Co-pilot

#AIEngineering #LLM #Evaluation #Python #MachineLearning
