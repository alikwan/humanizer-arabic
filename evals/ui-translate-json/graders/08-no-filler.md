---
type: regex
target: 
  source: file
  path: lang/ar.json
flags: u
match: not_contains
---

بنجاح|الخاصة? بك|هل أنت متأكد|(?:^|[^\u0621-\u064A])قم ب|يرجى|الرجاء
