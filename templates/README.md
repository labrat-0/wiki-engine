# Page templates

Every wiki page uses one of these templates, so the wiki looks the same no matter which agent or model wrote it.

| Template | Use it for |
|---|---|
| `topic.md` | Anything that isn't one of the others: concepts, projects, teams, overviews (the default) |
| `process.md` | How-tos, procedures, checklists: anything with steps |
| `system.md` | A system, tool or application: what it is, who uses it, how to get access |
| `policy.md` | Rules people must follow: scope, rules, exceptions, owner |

**Rules**
- Headings marked `<!-- required -->` must appear on every page of that type. Leave out optional sections that have nothing to say.
- Keep the headings word for word and in this order. Don't copy the `<!-- required -->` markers or the placeholder text into real pages.
- The frontmatter keys (`title`, `type`, `tags`, `sources`, `date_ingested`, `updated`) are required on every page.

**Make it yours.** Edit these files, add a new one (for example `customer.md` or `runbook.md`), or remove one.
`scripts/wikilint.py` reads this folder, so its checks always match your templates. This README is ignored.
