---
type: regex
target: 
  source: file
  path: lang/ar.json
flags: u
match: not_contains
---

(?:^|[^\u0621-\u064A])(?:يتم|سيتم|تتم)(?:[^\u0621-\u064A]|$)|من قِ?بل
