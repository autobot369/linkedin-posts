---
angle: observation
topic: "post on what longchain/langraph is, and why its so powerful with state agents"
source_note: 
visual_type: carousel
publish_date: 2026-06-19
generated: 2026-06-17
---

Most agent frameworks hide state. LangGraph makes it the foundation.

That difference is bigger than it sounds.

When state is implicit — living inside a prompt, reconstructed from conversation history — you can't inspect it. You can't branch on it reliably. You definitely can't pause and resume without losing the thread.

LangGraph gives you three primitives and not much else.

State is a typed object. Every node reads it and returns updated state. Edges decide what runs next, sometimes conditionally based on what state currently holds.

The simplicity is the point.

Because the structure is explicit, you get properties that feel almost surprising: mid-run persistence, single-node retries, conditional routing on real data instead of prompt instructions.

The pattern I keep seeing across agent projects: teams that treat state as an afterthought end up re-engineering from scratch when complexity hits. Teams that design the state schema first move faster later. 🧱

It's not glamorous work. Typing out what your agent needs to know and carry forward feels slow at the start.

It pays back later. I'm still finding the right heuristics for where to draw the boundaries.

What's your rule of thumb for deciding what belongs in LangGraph state versus what gets passed as tool output?
