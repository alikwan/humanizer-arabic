---
type: regex
target: 
  source: file
  path: final.md
flags: u
match: not_contains
---

[\u0621-\u064A][\u064B-\u0652]*\s?[,;?]
