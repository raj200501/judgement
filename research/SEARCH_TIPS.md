# Literature search without the (rate-limited, shared) WebSearch budget
WebSearch budget is shared across agents and can run out. Use the free arXiv API via curl (works from this container):
  curl -s "https://export.arxiv.org/api/query?search_query=all:%22natural+experiment%22+AND+all:agent&max_results=20&sortBy=relevance"
Fields: ti: (title) abs: (abstract) all: ; combine with +AND+ / +OR+ ; phrases with %22...%22 ; sortBy=relevance|submittedDate.
Parse with a small python snippet (titles in <title>, abstracts in <summary>, dates in <published>).
Semantic Scholar API (api.semanticscholar.org) is rate-limited (429) — use sparingly. WebFetch on arxiv.org/abs/<id> works.
Known related work found so far: "Causal Agent Replay: Counterfactual Attribution for LLM-Agent Failures" (arXiv 2606.08275,
Jun 2026; explicit do()-intervention + re-execution for single-run failure attribution); "From Noisy Traces to Root
Causes: Structural Trajectory Analysis and Causal Extraction for Agent Optimization" (arXiv 2607.07702, Jul 2026).
