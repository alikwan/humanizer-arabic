---
type: regex
target: 
  source: file
  path: final.md
flags: u
match: not_contains
---

(?:ع[\u064B-\u0652\u0670\u0640]*ب[\u064B-\u0652\u0670\u0640]*ق[\u064B-\u0652\u0670\u0640]*)
