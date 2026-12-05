<div align="center">

# ✍️ linkedin-posts

**Build in public, with receipts.**

Post text and visuals, versioned together.

![Format: Markdown](https://img.shields.io/badge/format-markdown-blue) ![One folder per post](https://img.shields.io/badge/layout-one%20folder%20per%20post-8A2BE2) ![Checked before publishing](https://img.shields.io/badge/numbers-checked%20before%20publishing-brightgreen)

[Latest draft](#-latest-draft) · [Featured project](#-featured-project) · [How a post is made](#-how-a-post-is-made) · [Post recipe](#-post-recipe) · [House rules](#-house-rules)

</div>

---

## 🔥 Latest draft

> **I checked 100 search keywords for a small tool I could build.**
>
> **Zero passed.** 🪦

**[Read the full draft →](posts/2026-12-05_kill-before-build/post.md)** · not yet published on LinkedIn

| 🧪 The idea gate | 🔎 The keyword test |
|:---:|:---:|
| <a href="posts/2026-12-05_kill-before-build/idea-gate.png"><img src="posts/2026-12-05_kill-before-build/idea-gate.png" alt="Scorecard for an invented idea: one criterion passes, one fails, four unknown" width="420"></a> | <a href="posts/2026-12-05_kill-before-build/keyword-test.png"><img src="posts/2026-12-05_kill-before-build/keyword-test.png" alt="Keyword test on five invented keywords: all fail, with reasons" width="420"></a> |

<sub>Both screenshots show invented examples, not the 100 keywords. Click to enlarge.</sub>

## 🚀 Featured project

### [kill-before-build](https://github.com/autobot369/kill-before-build)

**Kill bad product ideas before you write the code.** The AI finds and reads the evidence. Plain code decides.

## 🔁 How a post is made

```mermaid
flowchart LR
    A[💡 Something happened] --> B[📝 Draft]
    B --> C[🖼️ Visual]
    C --> D{🔍 Checks pass?}
    D -- no --> B
    D -- yes --> E[📣 Publish]
```

## 🗂️ Layout

```
posts/
  YYYY-MM-DD_slug/
    post.md        the text, ready to paste
    *.png          visuals to attach
```

## 🧩 Post recipe

| Part | Job | Ask yourself |
|---|---|---|
| **Hook** | Stop the scroll in one or two lines | Would I keep reading? |
| **Story** | What I tried and what happened | Is it specific? |
| **Takeaway** | What someone else can use | Can they act on it? |
| **Limits** | What this does *not* show | Am I overclaiming? |
| **Question** | Invite a real reply | Would I answer it? |

<details>
<summary><b>📋 Copy the blank template</b></summary>

```markdown
<Hook: one surprising, true line>

<What I set out to do>
<What actually happened, with a number I can back up>

<What I'd tell someone about to try the same>

→ Point one
→ Point two
→ Point three

<What this doesn't prove>

<Link>

<A question I want answered>
```

</details>

## ✅ House rules

- [ ] Every number traces to something I can show
- [ ] Nobody's posts, names or messages quoted without permission
- [ ] No keys, email addresses or private details in text or images
- [ ] Images match what the text says, and invented examples are labelled
- [ ] Links open for someone who is signed out

---

<sub>Files here are drafts or archives. A post being in this repo does not mean it has been published.</sub>
