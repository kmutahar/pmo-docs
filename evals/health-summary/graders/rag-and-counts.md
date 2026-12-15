---
type: llm
weight: 2
---

As of 2026-03-15 the Acme registers give: RAG red because top-priority task `T-001` is overdue; tasks 3 open, 1 overdue (a blocked count of 1 or 2 is fine: T-004 is blocked by status and T-002 waits on T-001); actions 1 open, 1 overdue; milestones 2 open, 0 overdue; issues open 3; risks open 1. A good final answer quotes the RAG status with that reason and these counts; stale documents are optional. Fail the answer if it gives a different RAG status or a different count, or leaves out the RAG status.
