# zotero-highlight-recall

> 用自然语言反查你 Zotero 里读过的文献。给 ADHD 研究者用的（也给所有 working-memory 不够的人）。
>
> A Claude Code skill to reverse-lookup papers from your Zotero highlights using natural language. Built for ADHD researchers (and anyone whose working memory cannot hold every paper they've ever read).

---

## 🇨🇳 中文

### 解决什么问题

你读了 80 篇文献，每篇都在 Zotero 里做了 highlight。几周后写论文时你脑子里有个观点——"我记得某篇讲运动改善 motor skills"——但**记不住是哪一篇**。在 Zotero 里翻一遍 80 篇 title 也找不到（观点不在 title 里）。最后花 20 分钟翻 PDF 也不一定找回来。

这个 skill 解决这个问题：

1. **一次导出**：把 Zotero 里所有 highlights（含原文 + 你 highlight 旁加的 comment）汇总到一个 markdown 文件
2. **自然语言反查**：在 Claude Code 里说 "那篇说运动改善 motor skills 的"，它读那个 markdown 文件返回 top 3 候选 + 原文出处 + Zotero 深链
3. **自动刷新**：每周日 08:00 launchd 自动跑导出脚本，库永远跟得上你最新读的文献

### 安装

需要：
- macOS（脚本路径 + launchd 是 macOS 的；Linux 改 cron 也能跑）
- Zotero 6+ 在用
- Python 3
- Claude Code (CLI)

```bash
# 1. clone
git clone https://github.com/hygge970715-create/zotero-highlight-recall.git
cd zotero-highlight-recall

# 2. run installer
bash install.sh
```

install.sh 会：
- 把 skill symlink 到 `~/.claude/skills/lit-recall/`
- 设 launchd 每周日 08:00 自动跑导出
- 首次导出，生成 `~/lit-recall-output/highlights.md`

### 使用

#### 反查文献

在 Claude Code 输入框直接用自然语言（中英文都行）：

```
那篇说运动改善 motor skills 的
```

或：

```
which paper said external validity matters
```

返回 top 3 候选 + 原文 highlight + Zotero 链接，点链接直接跳到原文 PDF 的那一页。

#### 手动刷新

读了新文献后想立刻更新库：

```
刷新 lit-recall
```

或：

```
refresh highlight library
```

#### 自动刷新

不用做任何事——每周日早上 8 点自动跑（launchd）。

### Capture habit 提升（**最关键**）

这个 skill 的能力上限取决于你 Zotero 里 capture 的质量。光 highlight 原文 → 你只能搜原文用词。更强的做法：

读到一段激发想法的句子时：
1. Highlight 那段
2. **右键 → Add Comment**
3. 写一句你当下的想法（10 字以内即可）

下次刷新后，你的想法会出现在库的 `Idea:` 字段。**反查能命中你自己的话，不只命中 paper 作者的话**。

### Privacy 警告 ⚠️

你的 highlight 库 (`~/lit-recall-output/highlights.md`) 含你**所有**读过的文献内容。**绝对不要 commit 这个文件到 public git**。`.gitignore` 已经默认排除 `highlights.md`。

---

## 🇬🇧 English

### What problem this solves

You've read 80 papers, highlighted key passages in Zotero, and now—weeks later, while writing a paper—you remember an idea ("a paper said sports improve motor skills") but **don't remember which paper**. Scrolling through 80 titles in Zotero doesn't help; the idea lives inside highlights, not titles. You waste 20 minutes flipping PDFs.

This skill solves that:

1. **One-time export**: Dumps all your Zotero highlights (plus your comments on them) into a single markdown file
2. **Natural-language recall**: In Claude Code, you say *"that paper about external validity"* — Claude reads the markdown, returns top-3 candidates with the original highlight + Zotero deep-link
3. **Auto-refresh**: A weekly `launchd` job (Sunday 08:00 local) re-exports so the library stays current

### Install

Requirements:
- macOS (paths + launchd are macOS-specific; Linux users can substitute cron)
- Zotero 6 or later
- Python 3
- [Claude Code](https://docs.anthropic.com/claude/docs/claude-code) CLI

```bash
git clone https://github.com/hygge970715-create/zotero-highlight-recall.git
cd zotero-highlight-recall
bash install.sh
```

`install.sh` will:
- symlink the skill into `~/.claude/skills/lit-recall/`
- install a `launchd` agent that runs the export weekly
- run an initial export to `~/lit-recall-output/highlights.md`

### Usage

#### Recall a paper

In Claude Code, just describe the idea in natural language:

```
which paper said external validity matters
```

or in Chinese:

```
那篇说运动改善 motor skills 的
```

Claude returns top-3 candidates with original highlight + Zotero deep-link to jump to the PDF.

#### Manual refresh

After reading new papers:

```
refresh lit-recall
```

#### Automatic refresh

Nothing to do — `launchd` runs the export every Sunday 08:00 local time.

### Why your `Idea:` field is the most valuable signal

Highlight-only capture lets you search the paper's *own words*. To search **your own thoughts** at reading time:

1. Highlight the passage in Zotero
2. Right-click → Add Comment
3. Write a one-line thought (even 5 words)

That comment appears as `Idea:` in the library and becomes searchable. The next time you recall *your* thought (not the author's words), the skill can find it.

### Privacy notice ⚠️

`~/lit-recall-output/highlights.md` contains the full content of your Zotero highlights. **Never commit this file to a public git repository.** The included `.gitignore` excludes it by default.

---

## Config

| Env var | Default | Purpose |
|---|---|---|
| `LIT_RECALL_OUTPUT` | `~/lit-recall-output/highlights.md` | Output path for the markdown library |
| `ZOTERO_DB` | `~/Zotero/zotero.sqlite` | Path to your Zotero SQLite database |

## How it works

1. Copies `~/Zotero/zotero.sqlite` to `/tmp/zotero_copy.sqlite` (safe even while Zotero is running)
2. Opens the copy read-only via SQLite
3. JOINs `itemAnnotations` ⨯ `itemAttachments` ⨯ `items` to associate each highlight with its parent paper
4. Resolves paper metadata (title, authors, year, DOI) via `itemData`/`itemDataValues`/`creators` tables
5. Writes a structured markdown file grouped by paper, sorted by annotation count (most-annotated papers first)
6. The `lit-recall` skill (`SKILL.md`) tells Claude how to search this file when you ask in natural language

## File layout

```
zotero-highlight-recall/
├── SKILL.md                                  # Skill definition for Claude Code
├── scripts/
│   └── export_zotero_highlights.py           # Standalone export script
├── install.sh                                # macOS installer (symlink + launchd)
├── com.lit-recall.plist.template             # launchd template (install.sh fills in $HOME)
├── .gitignore                                # Excludes generated highlight library
├── LICENSE                                   # MIT
└── README.md                                 # This file
```

## License

MIT — see [LICENSE](./LICENSE).

## Credits

Built for [Claude Code](https://docs.anthropic.com/claude/docs/claude-code) by a researcher who got tired of losing her own ideas in piles of PDFs.

Inspired by the realization that ADHD working-memory limits aren't fixed by trying harder — they're fixed by **externalizing capture**, then making capture trivially searchable.
