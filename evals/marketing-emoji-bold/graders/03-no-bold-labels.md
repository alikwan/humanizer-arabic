---
type: regex
target: 
  source: file
  path: final.md
flags: u
match: not_contains
---

\*\*[^*\n]{1,30}:\*\*
