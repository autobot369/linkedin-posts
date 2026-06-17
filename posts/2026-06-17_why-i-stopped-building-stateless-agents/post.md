---
angle: contrarian take
topic: "Why I stopped building stateless agents"
source_note: 
visual_type: carousel
publish_date: 2026-06-19
generated: 2026-06-17
---

Everyone's chasing stateless agents like they're the holy grail. Fine-grained control, easy scaling, no memory debt. Makes sense on paper. But I built an agent that forgot everything between calls and it was a nightmare. The Obsidian brain bot taught me something uncomfortable: statelessness is a premature optimization. You end up shoving context back in through every single prompt, duplicating state everywhere, and your system gets slower, not faster. Real work requires memory. Real reasoning requires continuity. The productivity gained from scaling isn't worth the cognitive friction you're adding to the agent itself. Sometimes the constraint you need isn't statelessness. It's clear state management.
