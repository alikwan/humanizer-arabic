---
type: regex
target: 
  source: file
  path: final.md
flags: u
match: not_contains
---

(?:ب[\u064B-\u0652\u0670\u0640]*م[\u064B-\u0652\u0670\u0640]*[اأإآٱ][\u064B-\u0652\u0670\u0640]*\s+[يى][\u064B-\u0652\u0670\u0640]*س[\u064B-\u0652\u0670\u0640]*[هة][\u064B-\u0652\u0670\u0640]*م[\u064B-\u0652\u0670\u0640]*)
