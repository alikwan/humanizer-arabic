---
type: regex
target: 
  source: file
  path: loan.html
flags: u
match: not_contains
---

(?:^|[^\u0621-\u064A])(?:يتم|سيتم|تتم)(?:[^\u0621-\u064A]|$)|من قِ?بل
