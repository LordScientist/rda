# 10. Going live: last, and optional

*Eyes: developer, with the user.*

Not a word about policies or cookies before step 9 is done. When the finished site is about to meet real visitors (their domain, customers, "make it official"), ask once: **"Before it goes live, do you want policies and a launch check, only the check, or neither?"** Then do what they said (`references/launch.md`). For sketches, class exercises, demos and previews, don't bring it up; if "put it online" could mean either, ask which.

```bash
node scripts/launch.mjs <address> --out .rda
python3 scripts/gate.py launch
```

**Done when** they have what they asked for, and nothing they didn't.
