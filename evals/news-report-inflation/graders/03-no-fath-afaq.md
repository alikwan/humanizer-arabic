---
type: regex
target: 
  source: file
  path: final.md
flags: u
match: not_contains
---

(?:ف[\u064B-\u0652\u0670\u0640]*ت[\u064B-\u0652\u0670\u0640]*ح[\u064B-\u0652\u0670\u0640]*\s+[اأإآ][\u064B-\u0652\u0670\u0640]*ف[\u064B-\u0652\u0670\u0640]*[اأإآٱ][\u064B-\u0652\u0670\u0640]*ق[\u064B-\u0652\u0670\u0640]*)
