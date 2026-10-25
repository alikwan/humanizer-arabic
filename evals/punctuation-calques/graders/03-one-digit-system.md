---
type: regex
target: 
  source: file
  path: final.md
flags: u
match: not_contains
---

^(?=[\s\S]*[0-9])(?=[\s\S]*[٠-٩])
