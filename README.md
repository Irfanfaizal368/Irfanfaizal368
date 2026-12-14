# Irfan Faizal · Applied AI Engineering

I’m interested in a practical question: **what should a model decide, and what should code verify?** My projects explore retrieval, LLM evaluation and data quality.

### [Contract Intelligence Engine](https://github.com/Irfanfaizal368/contract-intelligence-engine)

On 1,243 answerable CUAD questions, adding dense retrieval and reranking to keyword search raised **Recall@10 from 74.3% to 79.6%**. The full stack runs locally; the public demo uses BM25 to fit a 512 MB server.

[Try a sample contract](https://contract-intelligence-engine.onrender.com/) · [Compare retrieval methods](https://github.com/Irfanfaizal368/contract-intelligence-engine/blob/main/eval/results/cuad_retrieval.json)

### [Model Desk](https://github.com/Irfanfaizal368/llm-evaluation-lab)

Two models each routed 48 of 50 synthetic support tickets correctly. The smaller model got the refund status right **21 times versus 49** for the larger model. That gap blocked a switch to the cheaper model.

[Replay the decisions](https://irfanfaizal368.github.io/llm-evaluation-lab/) · [Inspect the predictions](https://github.com/Irfanfaizal368/llm-evaluation-lab/blob/main/web/challenge.json)

### [Pipeline Rescue](https://github.com/Irfanfaizal368/pipeline-rescue)

In a controlled test on real NYC taxi data, a report balanced to the cent but misclassified fees on **870 of 1,000 trips**. Python checks DuckDB’s output trip by trip, and LangGraph requires human approval before export.

[Watch the 52-second demo](https://github.com/Irfanfaizal368/pipeline-rescue/blob/main/evidence/demo.mp4) · [Review the repair tests](https://github.com/Irfanfaizal368/pipeline-rescue/blob/main/evidence/repairs.json)
