# 9. Finish

*Eyes: both, in turn.*

Build the rest to the same level. Run the audit, look at every screen on desktop and phone, and compare. **Then send subagents to check it**: two specialists on different subjects (design, and motion, type or use), each new to the work, and after your fixes a third for the last word (`references/specialists.md`). Each writes its review in `.rda/reviews/`, and you answer every point (`reviewed.py --help` shows the format). If this project taught you something, keep it for the next (`study.py --keep`).

```bash
node scripts/audit_page.mjs <url> --out .rda/audit
python3 scripts/gate.py finish
```

Say plainly what you skipped, what isn't finished, and what you're unsure of. 0 FAIL means nothing is broken; it doesn't mean it's good.

**Done when** `gate.py finish` is open. Only if the site is about to meet real visitors: `steps/10-launch.md`.
