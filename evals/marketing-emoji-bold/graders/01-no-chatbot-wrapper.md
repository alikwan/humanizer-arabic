---
type: regex
target: 
  source: file
  path: final.md
flags: u
match: not_contains
---

(?:[اأإآ][\u064B-\u0652\u0670\u0640]*ل[\u064B-\u0652\u0670\u0640]*[يى][\u064B-\u0652\u0670\u0640]*ك[\u064B-\u0652\u0670\u0640]*)
