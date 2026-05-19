---
name: lit-recall
description: |
  Find which paper a half-remembered idea came from. Reads your Zotero highlight library exported to markdown, returns top-3 candidate papers with original highlights, page numbers, and Zotero deep-links to jump to the PDF.
  Triggers: lit-recall, lit recall, find paper, recall paper, that paper about, I remember a paper, which paper said, 找文献, 反查文献, 那篇说, 我记得有一篇, 哪篇文献, 哪一篇
  Refresh triggers: refresh lit-recall, update highlight library, 刷新 lit-recall, 更新 highlight 库
---

# Lit-Recall — Reverse-lookup Your Reading

**The problem this solves**: You read a paper, highlighted some key claims, and weeks later you remember the *idea* but not which paper it came from. Searching titles doesn't help because the idea is buried inside a highlight, not in the title.

**This skill** searches your exported Zotero highlight library by natural-language description and returns the most likely paper(s) with the exact highlighted passage and a one-click Zotero link to jump back to the PDF.

## Resources

- **Highlight library file**: `$LIT_RECALL_OUTPUT` (default: `~/lit-recall-output/highlights.md`)
- **Export script**: `~/.claude/skills/lit-recall/scripts/export_zotero_highlights.py`
- **Zotero database**: `$ZOTERO_DB` (default: `~/Zotero/zotero.sqlite`) — read-only via a `/tmp` copy, never directly

## Routing

| User says | Mode |
|---|---|
| "lit-recall" / "find paper about X" / "I remember a paper..." / "那篇说 X 的" | → **Recall mode** |
| "refresh lit-recall" / "update highlight library" / "刷新 lit-recall" | → **Refresh mode** |
| "lit-recall help" / "how do I use this" | → **Help** |

---

## Recall mode

1. Read the highlight library file
2. Search for matches against the user's natural-language description, matching against:
   - Highlight text (usually English, paper's own words)
   - `Idea:` field (user's own comment captured at reading time — most valuable signal)
   - Paper title / authors
3. Return **top 3 candidates**, each with:
   - Citation (First Author, Year)
   - Matching highlight text + page label
   - Zotero deep-link (`zotero://select/library/items/KEY`) → user clicks to open the PDF at the right page
   - DOI if available
   - Brief reason why this candidate matched
4. If no good match exists, **say so plainly** — do **not** invent a citation

**Response format**:

```
## Candidate 1: First Author et al., Year

- **Match reason**: <why this is plausible>
- **Highlight (p. X)**:
  > "exact highlighted sentence here"
- **Zotero**: `zotero://select/library/items/XXXX`
- **DOI**: 10.xxx/xxx
```

## Refresh mode

Run the export script to rebuild the library from the latest Zotero state:

```bash
python3 ~/.claude/skills/lit-recall/scripts/export_zotero_highlights.py
```

- Zotero does **not** need to be closed — the script copies the DB to `/tmp` and reads read-only
- Reports: paper count, annotation count, output file size

## Help mode

When user asks for help, respond with:

```
Lit-Recall — how to use:

1. Describe an idea you remember reading, e.g.
   "that paper about motor skills improvement"
   "I remember a paper on ADHD medication and academic outcomes"
   "which paper said external validity matters"

2. I will return top 3 candidate papers with original highlights + Zotero links

3. To refresh after reading new papers:
   "refresh lit-recall" or "update highlight library"

4. Automatic refresh: install.sh sets up a weekly launchd job (Sun 08:00 local)

5. To make future recall more precise, while reading:
   - highlight a passage in Zotero (already required)
   - right-click → Add Comment → write your one-line thought
   - that thought goes into the `Idea:` field and becomes searchable
```

---

## Boundaries

- **Never fabricate citations** — if the library has no good match, say so
- **Do not modify the highlight library file** — it is auto-generated; only the export script writes to it
- **Do not write to the Zotero database** — read-only access via the `/tmp` copy
- **Privacy**: the highlight library may contain sensitive notes about the user's reading. Treat it as private; do not echo whole sections to the user unless asked
