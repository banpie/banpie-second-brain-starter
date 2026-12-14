![Second Brain Starter](assets/banner.png)

<p align="center">
  <a href="README.md">简体中文</a> | <b>English</b> · <a href="CHANGELOG.md">Changelog (v0.7.0)</a>
</p>

# Second Brain Starter (Local-First Context for AI Agents)

Give your local AI agent real, structured context about you — **About Me, Goals, Tasks & Projects** (plus optional **People** and **Expiring Items**) in plain Markdown files on your own computer. Every time you ask a question, your AI checks your folder first and catches what you forgot to mention.

For example, when you ask *"Help me plan next week"*, it replies with a schedule and adds:

> Visiting parents: you didn't mention it, so I didn't schedule it yet. Just a heads-up — the task *Set up parents' medical insurance family account* is due before X/X. Want to block a weekend for it?

Created by **Banpie** (`半撇`). Free, open-source (MIT), 100% local files.

> **For AI Agents**: Read [`AGENTS.md`](AGENTS.md) first, then follow [`说明/给AI的搭建流程.md`](说明/给AI的搭建流程.md) to guide the user through setup step by step.

## What You Need

Web-only chat apps cannot read folders on your computer. Use any **local AI client that can open a local folder**, such as:

- **Codex** (OpenAI) · **Claude** (Claude Code CLI / Desktop Code) · **Antigravity** (Google) · **T3 Code**
- **WorkBuddy** · **Doubao Desktop (Local Mode)** · **Cursor** · **Trae**

**Recommended (optional)**: [Obsidian](https://obsidian.md) (free Markdown app) to view the visual dashboard (`首页.md`) and Bases boards (`看板/*.base`). Works completely without Obsidian too — just ask your AI *"Show me my current overview"*.

## Get Started in 3 Steps

### Option 1: Download ZIP (Recommended)

1. Download the latest release ZIP from [Releases](https://github.com/banpie/banpie-second-brain-starter/releases) (or clone/download this repo) and unzip it into a folder (e.g. `Second Brain`).
2. Open that folder in your local AI client.
3. Send this prompt:

```text
Please follow the instructions in this folder to set up my Second Brain and help me add my first batch of content.
```

### Option 2: Paste the GitHub URL

1. Create an empty folder on your computer and open it with your local AI client.
2. Send:

```text
Please follow this repository to set up a Second Brain in the current folder and walk me through adding my first batch of content: https://github.com/banpie/banpie-second-brain-starter
```

## Key Features

- **1-Minute Live Demo First**: Comes with a fictional persona (*Ahe*) whose dates auto-shift to today so you experience proactive reminders in the first minute before replacing it with your own data.
- **Fast Onboarding (2 Paths)**:
  - **Import Existing Data (Read-Only)**: Scan existing note folders or import local AI chat histories (**Codex, Claude Code, WorkBuddy, Antigravity — both standalone & T3 Code**, plus ChatGPT/Claude web export ZIPs). Automatically masks phone numbers, IDs, card numbers, passwords, and API keys, and generates a compact `00_精华总览.md` digest for fast extraction.
  - **Start from Scratch**: Drop a resume/bio or answer a 30-second starter checklist in one message.
- **Structured Task Cards**: Templates include YAML frontmatter plus a clean Markdown body (`Current Snapshot / Background / Progress Log / Decisions & Outputs / Links`) so tasks stay resumable across sessions.
- **Built-in Growth Guardrails**: Starts flat and lightweight (5 core folders) so beginners aren't overwhelmed, while `AGENTS.md` embeds a 6-domain taxonomy (Productivity / Finance / Creation / Work & Business / Life / Resources). Once top-level content folders exceed 6, the AI proactively offers a one-step upgrade into numbered domain folders (`01_效率`, `02_财务`, etc.) and updates board paths automatically.
- **Guided Daily Check-in & Obsidian Setup**: At the end of onboarding, the AI offers to set up a daily 8:00 AM scheduled check-in (on clients with native scheduling) and checks/guides opening the folder in Obsidian.
- **Non-Destructive Upgrades**: Keeping `VERSION` in your folder lets you ask your AI *"Check for template updates"* anytime — it updates only rules, templates, and scripts without touching your personal notes.

## Privacy

- All notes live strictly in your local folder. Note that whatever AI client/model you choose will process the files it reads just like a normal chat.
- Never store passwords, OTPs, full phone numbers, bank card numbers, or full ID/passport numbers (keep only the last 4 digits for expiring documents).
- Never push your personal Second Brain folder to a public repository.

## License

[MIT](LICENSE)
