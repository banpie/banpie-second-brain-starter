![Second Brain Starter](assets/banner.png)

<p align="center">
  <a href="README.md">简体中文</a> | <b>English</b> · <a href="CHANGELOG.md">Changelog (v1.1.2)</a>
</p>

# Second Brain Starter (Local-First Context for AI Agents)

> **Language Note**: This template's internal rules (`AGENTS.md`), frontmatter properties, folder names, views, and sample notes are written in **Simplified Chinese**. This English README is an overview guide for international readers.

Give your local AI agent real, structured context about you — **Profile, Goals, Projects, and Tasks** (plus optional **People** and **Expiring Items**) organized in a clean, scalable **numbered-domain + OS** folder architecture on your own computer. Every time you ask a question, your AI checks your folder first and catches what you forgot to mention.

For example, when you ask *"Help me plan next week"*, it replies with a schedule and adds:

> Visiting parents: you didn't mention it, so I didn't schedule it yet. Just a heads-up — the task *Set up parents' medical insurance family account* is due before X/X. Want to block a weekend for it?

Created by **Banpie** (`半撇`). Free, source-available ([MITNC-1.0](LICENSE), MIT + No Claude), local Markdown files you fully own.

> **For AI Agents**: Read [`AGENTS.md`](AGENTS.md) and [`用户自定义规则.md`](用户自定义规则.md) first, then follow [`说明/给AI的搭建流程.md`](说明/给AI的搭建流程.md) to guide the user through setup step by step.

## What You Need

Web-only chat apps cannot read folders on your computer. Use any **local AI client that can open a local folder**, such as:

- **Codex** (OpenAI) · **Antigravity** (Google) · **T3 Code**
- **WorkBuddy** · **Doubao Desktop (Local Mode)** · **Cursor** · **Trae**

**Recommended (optional)**: [Obsidian](https://obsidian.md) (free Markdown app) to view the 5-panel dashboard (`首页.md`) and Bases views (`_系统/视图/*.base`). Works completely without Obsidian too — ask your AI *"给我看看我现在都有什么"* (*"Show me my current overview"*) for the exact same 5-section plain-text dashboard.

## Get Started in 3 Steps

### Option 1: Download ZIP (Recommended)

1. Download the latest release ZIP from [Releases](https://github.com/banpie/banpie-second-brain-starter/releases) and unzip it into a folder (e.g. `Second Brain`).
2. Open that folder in your local AI client.
3. Send the onboarding prompt (Chinese):

```text
请按这个文件夹里的说明，帮我搭好第二大脑，然后带我放进第一批内容。
```

### Option 2: Paste the GitHub URL

1. Create an empty folder on your computer and open it with your local AI client.
2. Send:

```text
请按这个仓库的说明，在当前文件夹帮我搭一个第二大脑，然后带我放进第一批内容：https://github.com/banpie/banpie-second-brain-starter
```

## Architecture & Key Features (v1.1.2)

- **Complete Numbered Domains (00–06 + 98/99) & 14 Standard Templates from Day 1**:
  - `00_收集箱/` (Inbox)
  - `01_效率/` (`个人档案/`, `目标OS/`, `项目OS/`, `任务OS/`, `复盘OS/`) — **start here** (plus scheduled daily check-in) to get running in minutes
  - `02_财务/` (`财务OS/`, `保险OS/`) · `03_创作/` (`内容OS/`, `笔记OS/`) · `04_商业/` (`合作OS/`)
  - `05_生活/` (`人物OS/`, `健康OS/`, `娱乐旅行OS/`) · `06_资源/` (`到期OS/`, `读书OS/`, `物品OS/`)
  - `98_临时工作台/` (Scratchpad for AI temporary drafts/scripts — keeps root clean) · `99_归档/` (Archive)
  - `assets/` at root (default Obsidian attachment & image folder) · `_系统/` (`模板/` with 14 Chinese YAML templates, `视图/`, `工具/`, isolated `示例资料/`).
- **True Project Management**: Dedicated project cards (`01_效率/项目OS/`) with goals, stages, completion criteria, and task reverse-lookup views — projects persist even after all tasks are completed.
- **Physical Sample Isolation**: The fictional persona (*Ahe*) lives strictly under `_系统/示例资料/`. Production views, reverse lookups, and daily check-ins only ever read your real folders.
- **Official vs. User Rules Split**: `AGENTS.md` (official rules, <16KB) is separated from `用户自定义规则.md` (your personal habits, custom OS mappings, and templates). Safe upgrades back up official files, show diffs first, and never touch your notes or custom rules.
- **Zero-Dependency Correction, Aliases & Health Check**: Updating a changed plan or deadline overwrites the top current state and logs one line at the bottom (no duplicate cards, no stale reminders); people cards support `别名` (aliases) and fact-first prompts; answers cite note titles/dates and state gaps honestly; ask *"帮我给第二大脑做个体检"* for a read-only check of duplicates, broken links, and stale inbox items.
- **Hardened History Import Script**: Read-only import for Codex, Claude Code, WorkBuddy, Antigravity (standalone & T3 Code), and ChatGPT/Claude web exports. `--count` reads metadata only, redaction covers titles/filenames/digests/body, and each run writes into an isolated temporary subdirectory without ever deleting existing user `.md` files.

## Privacy

- All notes live strictly in your local folder on your own computer. **Note**: Any content you ask your AI agent to read (notes, resumes, or redacted chat excerpts) is sent to your chosen AI model provider for processing, just like a normal chat.
- Redaction scripts make a best-effort attempt to mask phone numbers, IDs, card numbers, passwords, and API keys, but cannot guarantee 100% zero leakage — always review before saving and never store full sensitive numbers or passwords.
- Never push your personal Second Brain folder to a public repository.

## License

[MITNC-1.0 (MIT + No Claude)](LICENSE)
