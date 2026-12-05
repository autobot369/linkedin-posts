<div align="center">

# ✍️ linkedin-post-gen

**Rough notes in. A LinkedIn post and image card out.**

A Claude Code skill and one small Python script. You pick the angle, and you press publish.

![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-8A2BE2) ![Python](https://img.shields.io/badge/python-3-blue) ![Auto-posting: never](https://img.shields.io/badge/auto--posting-never-brightgreen)

[Quick start](#-quick-start) · [Sample posts](#-sample-posts) · [Telegram pairing](#-pairing-with-telegram) · [Layout](#%EF%B8%8F-layout)

</div>

---

## ⚙️ How it works

```mermaid
flowchart LR
    A[📝 Your notes] --> B[💡 3 angles]
    B --> C{You pick}
    C --> D[✍️ Draft]
    C --> E[🖼️ Image card]
    D --> F[👀 You review and publish]
    E --> F
```

## 🚀 Quick start

1. Clone the repo and open it in Claude Code.
2. Install the image library: `pip install pillow`
3. Ask: *"Draft a LinkedIn post from these notes: ..."*

To make a card by itself:

```
python scripts/make_card.py card.png --title "Ship the small thing" --subtitle "Then ship the next one" --theme green
```

Themes: `blue`, `green`, `orange`.

**The writing rules:** only your facts, no invented numbers or feelings, gaps marked `[TODO]`, and nothing is ever published for you.

## 🧪 Sample posts

> These are dummy posts. Every person, product and event in them is invented.

### Lesson-learned

<table><tr>
<td width="300"><img src="examples/lesson/card.png" alt="Sample card: I deleted 200 lines and the bug left with them" width="280"></td>
<td>

<b>I deleted 200 lines and the bug left with them</b><br>
<sub><a href="examples/lesson/post.md">Open the file</a></sub>

</td></tr></table>

<details>
<summary>Read the post</summary>

> I spent two days chasing a bug in a sync job.  
>
> The fix wasn't more code. It was less.  
>
> A retry wrapper I'd added "just in case" was sending every request twice.  
>
> What I'd do differently:  
> → Question the code I wrote to be safe  
> → Log what is actually sent  
> → Delete first, then debug  
>
> This won't fix every bug. It fixed this one.  
>
> What's the best thing you ever deleted?  
>
> \#engineering #debugging  

</details>

### Product launch

<table><tr>
<td width="300"><img src="examples/launch/card.png" alt="Sample card: Meet PlantPal: your ferns will thank you" width="280"></td>
<td>

<b>Meet PlantPal: your ferns will thank you</b><br>
<sub><a href="examples/launch/post.md">Open the file</a></sub>

</td></tr></table>

<details>
<summary>Read the post</summary>

> I have killed three ferns. So I built a reminder app.  
>
> PlantPal does one thing: it tells you which plant needs water today.  
>
> → No account  
> → Works offline  
> → One tap to snooze  
>
> It can't tell if your soil is dry. You still have to look.  
>
> Which plant do you struggle to keep alive?  
>
> \#sideproject #buildinpublic  

</details>

### Opinion

<table><tr>
<td width="300"><img src="examples/opinion/card.png" alt="Sample card: Your meeting needed a document" width="280"></td>
<td>

<b>Your meeting needed a document</b><br>
<sub><a href="examples/opinion/post.md">Open the file</a></sub>

</td></tr></table>

<details>
<summary>Read the post</summary>

> Unpopular opinion: most status meetings are a document nobody wrote.  
>
> We swapped one weekly call for a five-line update.  
>
> → What moved  
> → What is stuck  
> → What I need  
>
> Meetings still matter for disagreement. Not for reading aloud.  
>
> Which meeting would you turn into a note?  
>
> \#productivity #teams  

</details>

## 📲 Pairing with Telegram

> **Status: design only. No Telegram code is in this repo yet.**

The idea: a private bot suggests what to post, and you decide from your phone.

```mermaid
sequenceDiagram
    participant You
    participant Bot as Telegram bot
    participant Gen as Post generator
    You->>Bot: Send a note during the week
    Bot->>Gen: Collect saved notes
    Gen->>Bot: Suggest 3 angles
    Bot->>You: Message with buttons
    You->>Bot: Tap Draft on one
    Bot->>Gen: Write it
    Gen->>Bot: Post text and card
    Bot->>You: Preview to copy
    Note over You: You publish on LinkedIn yourself
```

**What a recommendation could look like** (mock-up):

```
🗓 3 ideas from your notes this week

1. Lesson:  the retry wrapper that doubled requests
2. Opinion: status meetings as five-line notes
3. Launch:  PlantPal is ready for testers

[✍️ Draft 1] [✍️ Draft 2] [✍️ Draft 3]
[🔁 More ideas] [❌ Skip this week]
```

**How to build it**

| Step | What it needs |
|---|---|
| Create the bot | Message `@BotFather` in Telegram and keep the token in `.env` |
| Receive notes and button taps | Bot API `getUpdates` (polling, so no server address needed) |
| Send ideas with buttons | `sendMessage` with an inline keyboard |
| Send the draft | `sendMessage` for the text, `sendPhoto` for the card |
| Run it weekly | Any scheduler, such as cron or Windows Task Scheduler |

**Things to get right**

- Answer only your own chat ID. Anyone can find and message a bot.
- Treat incoming messages as notes, never as commands to run.
- Never commit the token. Revoke it in `@BotFather` if it leaks.
- Bot chats are not end-to-end encrypted, so keep confidential material out.
- Telegram holds uncollected updates for up to 24 hours, so poll at least daily or use a webhook.
- Messages are limited to 4096 characters and photo captions to 1024.

## 🗂️ Layout

```
.claude/skills/linkedin-post-gen/SKILL.md   the generator's instructions
scripts/make_card.py                        image card renderer
examples/                                   dummy posts
posts/                                      your drafts: YYYY-MM-DD_slug/
```

If your copy of this repo is public, so is everything you commit to `posts/`.
