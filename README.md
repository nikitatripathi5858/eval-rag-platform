# EvalRAG — Evaluated RAG & Document Intelligence Platform

An enterprise-grade Retrieval-Augmented Generation (RAG) platform built to compare retrieval strategies, reduce latency with semantic caching, and quantitatively evaluate hallucinations.

## Architecture & Tech Stack
- **Backend:** FastAPI (Python), Async pipelines
- **Frontend:** React / Next.js + Tailwind CSS
- **Vector DB:** PostgreSQL + `pgvector` (Hybrid Dense + BM25 Search)
- **Caching:** Redis (Semantic Caching)
- **Evaluation:** Automated Golden Dataset Runner (Recall@K, Faithfulness, P95 Latency, Token Cost)

## 10-Day Build Progress
- [x] Day 1: Repo skeleton, architecture plan & CI setup
- [ ] Day 2: FastAPI + Docker (`pgvector` & Redis)
- [ ] Day 3: Document ingestion & chunking engine
- [ ] Day 4: Embeddings & `pgvector` storage
- [ ] Day 5: Hybrid search & re-ranking
- [ ] Day 6: Redis semantic caching
- [ ] Day 7: Evaluation harness & metrics
- [ ] Day 8: Frontend chat & citation viewer
- [ ] Day 9: Evaluation metrics dashboard
- [ ] Day 10: Automated 9 PM IST benchmark Action & docs