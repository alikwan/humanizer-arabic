---
type: regex
target: 
  source: file
  path: final.md
flags: u
match: not_contains
---

(?:[هة][\u064B-\u0652\u0670\u0640]*ل[\u064B-\u0652\u0670\u0640]*\s+ت[\u064B-\u0652\u0670\u0640]*و[\u064B-\u0652\u0670\u0640]*د[\u064B-\u0652\u0670\u0640]*)
