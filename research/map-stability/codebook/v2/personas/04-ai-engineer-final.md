Persona: AI engineer who ships LLM features, attends AI Engineer Summit and World's Fair every year
Read: 04-ai-engineer.md, packet-v2.md

## 1. Main objection and verdict

v1: "crams the whole AI engineering stack (agents, MCP, RAG, evals, observability, guardrails, security) into one region, so the builder half of 'one complete map' is a single blob."

Verdict: **partly**

## 2. Why

Security and coding now have their own homes, so the blob is smaller. But "Building AI agents" still holds agents, MCP, memory, RAG, prompts, context, app evals, observability and guardrails in one region. It has the most splits on the map (666) and is 60% talks once pooled. The World's Fair floor is still one room.

## 3. My top 5

- Done: AI security. 652 works, 74% clear-cut. "Your LLM Stack Is a 2008 Database With Better Marketing" scores 1.00.
- Done: a design region with generative UI. "Generative UI: LLMs are Effective UI Generators" scores 0.98.
- Done on paper: tie-break rules. The classifier ignores them half the time. Agents/business is still the fuzziest border (139). "Building GTM AI Agents" is 0.50/0.49. "Is the Agent Harness Dead?" is 0.51/0.49.
- Half done: Models. Lab money moved out and benchmarks moved out. It was not split, and it is still 81% raw HN.
- Not done: the three-way split of agents. Evals got worse. "evals" is a top phrase in two regions now. "Taming Rogue AI Agents with Observability-Driven Evaluation" goes to agents. "CRM-Agent-Bench" is 0.50/0.49. No engineer splits evals into model evals and app evals.

## 4. First change

Give evals one home. Move app evals and observability out of "Building AI agents" and into an "Evals and benchmarks" region. Then split what is left into "Agents and tool use" and "RAG and context". Builder work still drops into no home: "Universal Claude.md – cut Claude output tokens" (0.32), "Which table format do LLMs understand best?" (0.39). That is context engineering.

## 5. Names

- "Research and writing tools" is a grab bag. It puts the Erdős proof (1.00) next to co-writing.
- "Trust and reliance": "reliance" is HCI jargon.
- "Model behaviour": research talk. Say "Evals and benchmarks".
- "Building AI agents" is too narrow a label for a region that also holds RAG and prompts.
- 14 of 18 names still use "X and Y".
