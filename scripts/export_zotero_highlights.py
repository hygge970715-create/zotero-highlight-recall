#!/usr/bin/env python3
"""
Export all Zotero highlights/annotations to a single searchable markdown file.

Reads Zotero's SQLite database (read-only via a /tmp copy), extracts every
annotation (highlight, note, ink, image) and its parent paper metadata, and
writes a structured markdown file with each annotation tagged by paper + page
+ Zotero deep-link.

Output path priority:
  1. $LIT_RECALL_OUTPUT (env var, absolute path)
  2. ~/lit-recall-output/highlights.md (default)

Usage:
  python3 export_zotero_highlights.py
  LIT_RECALL_OUTPUT=~/my/custom/path.md python3 export_zotero_highlights.py
"""

import os
import shutil
import sqlite3
import sys
from datetime import datetime

ZOTERO_DB = os.path.expanduser(
    os.environ.get('ZOTERO_DB', '~/Zotero/zotero.sqlite')
)
DB_COPY = '/tmp/zotero_copy.sqlite'
OUTPUT_PATH = os.path.expanduser(
    os.environ.get('LIT_RECALL_OUTPUT', '~/lit-recall-output/highlights.md')
)

TYPE_NAMES = {1: 'highlight', 2: 'note', 3: 'image', 4: 'ink', 5: 'underline'}


def main():
    if not os.path.exists(ZOTERO_DB):
        print(f"ERROR: Zotero DB not found at {ZOTERO_DB}", file=sys.stderr)
        print("Set ZOTERO_DB env var if your Zotero data is elsewhere.", file=sys.stderr)
        sys.exit(1)

    shutil.copy2(ZOTERO_DB, DB_COPY)

    conn = sqlite3.connect(f'file:{DB_COPY}?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    def get_field(paper_id, field_name):
        cur.execute(
            """SELECT v.value FROM itemData d
               JOIN itemDataValues v ON d.valueID = v.valueID
               JOIN fields f ON d.fieldID = f.fieldID
               WHERE d.itemID = ? AND f.fieldName = ?""",
            (paper_id, field_name),
        )
        r = cur.fetchone()
        return r[0] if r else None

    def get_authors(paper_id):
        cur.execute(
            """SELECT c.firstName, c.lastName FROM itemCreators ic
               JOIN creators c ON ic.creatorID = c.creatorID
               WHERE ic.itemID = ? ORDER BY ic.orderIndex""",
            (paper_id,),
        )
        return [(r[0] or '', r[1] or '') for r in cur.fetchall()]

    cur.execute(
        """SELECT ann.itemID, ann.parentItemID AS attach_id,
                  att.parentItemID AS paper_id,
                  ann.type, ann.text, ann.comment, ann.color,
                  ann.pageLabel, ann.sortIndex,
                  ann_it.key AS ann_key, paper_it.key AS paper_key
           FROM itemAnnotations ann
           JOIN items ann_it ON ann.itemID = ann_it.itemID
           JOIN itemAttachments att ON ann.parentItemID = att.itemID
           JOIN items paper_it ON att.parentItemID = paper_it.itemID
           ORDER BY paper_it.itemID, ann.sortIndex"""
    )
    annotations = cur.fetchall()

    papers = {}
    for ann in annotations:
        pid = ann['paper_id']
        if pid not in papers:
            title = get_field(pid, 'title') or '(no title)'
            date = get_field(pid, 'date') or ''
            year = date.split('-')[0] if date else 'n.d.'
            doi = get_field(pid, 'DOI')
            authors = get_authors(pid)
            papers[pid] = {
                'title': title,
                'year': year,
                'doi': doi,
                'authors': authors,
                'key': ann['paper_key'],
                'anns': [],
            }
        papers[pid]['anns'].append(ann)

    type_counts = {}
    for a in annotations:
        type_counts[a['type']] = type_counts.get(a['type'], 0) + 1

    out = []
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    out.append('---')
    out.append('title: Zotero Highlight Library')
    out.append(f'last_export: {now}')
    out.append(f'papers_count: {len(papers)}')
    out.append(f'annotations_count: {len(annotations)}')
    out.append('source: Zotero SQLite')
    out.append('generator: zotero-highlight-recall')
    out.append('---')
    out.append('')
    out.append('# Zotero Highlight Library')
    out.append('')
    out.append(f'> Auto-exported from Zotero on {now}  ')
    out.append(f'> {len(papers)} papers / {len(annotations)} annotations')
    out.append('')
    out.append('## How to use')
    out.append('')
    out.append('- **Cmd+F** global search for any phrase you remember')
    out.append('- **Ask Claude with `lit-recall` skill**: natural-language paper lookup')
    out.append('- **Click `zotero://` link** under each paper to jump to PDF page')
    out.append('')
    out.append('## Annotation breakdown')
    out.append('')
    for t, n in sorted(type_counts.items()):
        out.append(f'- {TYPE_NAMES.get(t, "other")}: {n}')
    out.append('')
    out.append('---')
    out.append('')

    for pid, p in sorted(papers.items(), key=lambda x: -len(x[1]['anns'])):
        if p['authors']:
            first = p['authors'][0]
            last = first[1] or first[0]
            if len(p['authors']) > 1:
                cit = f"{last} et al., {p['year']}"
            else:
                cit = f"{last}, {p['year']}"
        else:
            cit = f"Unknown, {p['year']}"

        out.append(f"## {p['title']}")
        out.append('')
        out.append(f"- **Citation**: {cit}")
        if p['doi']:
            out.append(f"- **DOI**: {p['doi']}")
        out.append(f"- **Zotero**: `zotero://select/library/items/{p['key']}`")
        out.append(f"- **Annotations**: {len(p['anns'])}")
        out.append('')

        for ann in p['anns']:
            t = TYPE_NAMES.get(ann['type'], 'other')
            page = ann['pageLabel'] or '?'
            text = (ann['text'] or '').strip()
            comment = (ann['comment'] or '').strip()

            if t in ('highlight', 'underline'):
                if text:
                    out.append(f"> [{t}, p.{page}] {text}")
                if comment:
                    out.append('')
                    out.append(f"  **Idea**: {comment}")
            elif t == 'note':
                content = comment or text
                if content:
                    out.append(f"**[note, p.{page}]** {content}")
            elif t in ('image', 'ink'):
                if comment:
                    out.append(f"**[{t}, p.{page}]** {comment}")
            out.append('')

        out.append('---')
        out.append('')

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))

    print(f"papers: {len(papers)}")
    print(f"annotations: {len(annotations)}")
    print(f"output: {OUTPUT_PATH}")
    print(f"size: {os.path.getsize(OUTPUT_PATH):,} bytes")


if __name__ == '__main__':
    main()
