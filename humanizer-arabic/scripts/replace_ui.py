#!/usr/bin/env python3
"""يستبدل نصوص الواجهة في الشفرة، ويتوقف إذا خالف عدد المواضع ما توقعته.

الاستعمال:
  python3 replace_ui.py changes.txt                      تجربة: يعرض ما سيتغير، ولا يكتب
  python3 replace_ui.py changes.txt --write              يكتب إذا طابقت الأعداد كلها، وإلا فلا يكتب شيئًا
  python3 replace_ui.py changes.txt --tests tests        ويذكر الاختبارات التي فيها النص القديم

ملف التغييرات، سطر لكل تغيير:
  @resources/views/orders            الملف أو المجلد الذي تخصه الأسطر التالية
  الوكيل المسؤول => الموظف المسؤول        يُتوقع موضع واحد
  الوكيل => الموظف x4                  يُتوقع أربعة مواضع في @ كله
  # تعليق

تُنفَّذ الأسطر بترتيبها، فابدأ بالأطول. ويطابق النص بحروفه، فيشمل ما هو جزء من كلمة أطول.
رمز الخروج 1 إذا اختلف عدد.
"""
import argparse, os, re, sys

sys.dont_write_bytecode = True      # لا يترك ملفات في مجلد المهارة
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lint_ui import CODE, SKIP

TEXT = CODE + ('.json', '.po', '.arb', '.xml', '.yml', '.yaml', '.csv', '.md', '.mjs')
# تأكيد غياب نص: يبقى ناجحًا بعد تغيير النص، فلا يفحص شيئًا.
ABSENCE = re.compile(r'dontsee|notcontain|assertnot|doesnotmatch|notequal|notmatch|\bnot\.|missing|refute|assertfalse', re.I)


def files_in(path):
    if os.path.isfile(path):
        return [path]
    out = []
    for folder, dirs, names in os.walk(path):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and (d not in SKIP or d in ('tests', 'test')))
        out += [os.path.join(folder, n) for n in sorted(names) if n.endswith(TEXT)]
    return out


def read(path):
    with open(path, encoding='utf-8', newline='') as file:
        return file.read()


def parse(text):
    """يعيد (المسار، القديم، الجديد، العدد المتوقع، رقم السطر)."""
    scope, out = None, []
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('@'):
            scope = line[1:].strip()
            if not os.path.exists(scope):
                sys.exit(f'السطر {number}: المسار غير موجود: {scope}')
            continue
        parts = line.split(' => ')
        if len(parts) != 2 or not parts[0].strip() or scope is None:
            sys.exit(f'السطر {number}: اكتب @المسار أولًا، ثم «القديم => الجديد».')
        count = re.search(r'\s+x(\d+)$', parts[1])
        new = parts[1][:count.start()] if count else parts[1]
        out.append((scope, parts[0].strip(), new.strip(), int(count[1]) if count else 1, number))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('changes'); ap.add_argument('--write', action='store_true'); ap.add_argument('--tests')
    a = ap.parse_args()
    changes, texts, original, wrong = parse(read(a.changes)), {}, {}, 0
    for scope, old, new, expected, number in changes:
        found = []
        for path in files_in(scope):
            if path not in texts:
                try:
                    texts[path] = original[path] = read(path)
                except UnicodeDecodeError:
                    continue
            n = texts[path].count(old)
            if n:
                found.append((path, n))
        total = sum(n for _, n in found)
        if total != expected:
            wrong += 1
            print(f'✗ السطر {number}: «{old}» في {total}، والمتوقع {expected}')
            for path, n in found:
                print(f'    {path}: {n}')
            continue
        for path, _ in found:
            texts[path] = texts[path].replace(old, new)
    changed = [p for p in texts if texts[p] != original[p]]
    if a.tests:
        olds = [old for _, old, *_ in changes]
        for path in files_in(a.tests):
            try:
                lines = read(path).splitlines()
            except UnicodeDecodeError:
                continue
            for i, line in enumerate(lines, 1):
                hit = next((old for old in olds if old in line), None)
                if hit:
                    mark = 'تأكيد غياب، ينجح بلا فحص' if ABSENCE.search(line) else 'نص قديم'
                    print(f'  اختبار [{mark}] {path}:{i}: «{hit}»')
    if wrong:
        print(f'لم يُكتب شيء. أسطر خالف عددها: {wrong} من {len(changes)}')
        sys.exit(1)
    if a.write:
        for path in changed:
            with open(path, 'w', encoding='utf-8', newline='') as file:
                file.write(texts[path])
    print(f"{'تم التعديل' if a.write else 'تجربة بلا كتابة'}. التغييرات: {len(changes)}، والملفات: {len(changed)}")


if __name__ == '__main__':
    main()
