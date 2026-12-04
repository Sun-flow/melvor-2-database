# Notes for the backend

Things the site still shows as words because the export gives them no structure, collected while
rolling out the requirement pills (`docs/display-methods.md`). Each entry says where the words come
from and what structure would let the site draw them. Ingest these into the table (dataframe)
implementation; remove an entry once the export carries the structure.

## Requirement kinds with no drawing yet

A requirement whose pill has no shape falls back to its words (`req.words`, built by
`m2db/server.py` `req_parts` from the row's own fields). The site marks each such span with
`data-req-type`, so the built pages can be counted:

```
grep -rhoE 'data-req-type="[A-Za-z]+"' site/dist-overhaul | sort | uniq -c | sort -rn
```

The counts from the latest build are listed below by the rollout.

## Lines that are words only

- **`unlock_criteria` "quest_content" and "none" blocks**: states, not requirements; shown as muted
  words. No structure needed.
