#!/usr/bin/env python3
"""يستبدل نصوص الواجهة في الشفرة، ويتوقف إذا خالف عدد المواضع ما توقعته.

الاستعمال:
  python3 replace_ui.py changes.txt                      تجربة: يعرض ما سيتغير، ولا يكتب
  python3 replace_ui.py changes.txt --write              يكتب إذا طابقت الأعداد كلها، وإلا فلا يكتب شيئًا
  python3 replace_ui.py changes.txt --tests tests        ويذكر الاختبارات التي فيها النص القديم
  python3 replace_ui.py changes.txt --write --write-tests tests   ويحدّث هذه الاختبارات، إلا ما يؤكد غياب نص

ملف التغييرات، سطر لكل تغيير:
  @resources/views/orders            الملف أو المجلد الذي تخصه الأسطر التالية
  الوكيل المسؤول => الموظف المسؤول        يُتوقع موضع واحد
  الوكيل => الموظف x4                  يُتوقع أربعة مواضع في @ كله
  # تعليق

تُنفَّذ الأسطر بترتيبها، فابدأ بالأطول. ويطابق النص بحروفه، فيشمل ما هو جزء من كلمة أطول.
والعدد يشمل التعليقات، وإذا اختلف عدد ظهر كل موضع بسطره.
رمز الخروج 1 إذا اختلف عدد.
"""
import argparse, os, re, sys

sys.dont_write_bytecode = True      # لا يترك ملفات في مجلد المهارة
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lint_ui import A, CODE, COMMENT, SKIP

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


def places(text, old):
    """(رقم السطر، نصه، هل هو في تعليق) لكل موضع."""
    comments = [m.span() for m in COMMENT.finditer(text)]
    for m in re.finditer(re.escape(old), text):
        start, end = text.rfind('\n', 0, m.start()) + 1, text.find('\n', m.end())
        line = text[max(start, m.start() - 50):min(end if end >= 0 else len(text), m.end() + 50)]
        yield text.count('\n', 0, m.start()) + 1, line.strip(), any(a <= m.start() < b for a, b in comments)


def update_tests(folder, changes, texts, write):
    """يعرض أسطر الاختبارات التي فيها نص قديم، ويحدّثها إذا طُلب. يعيد {المسار: النص الجديد}."""
    new = {}
    for _, old, to, *_ in changes:
        new.setdefault(old, set()).add(to)
    # مرور واحد والأطول أولًا، حتى لا يُستبدل نص جديد فيه لفظ قديم. ولا يطابق جزءًا من كلمة،
    # والنص الذي يبدأ بعلامة ترقيم («. وانتهى الطلب») قد تسبقه كلمة.
    letter = re.compile(f'[{A}]')
    whole = lambda old: (f'(?<![{A}])' if letter.match(old) else '') + re.escape(old) + (f'(?![{A}])' if letter.match(old[-1]) else '')
    rx = re.compile('|'.join(map(whole, sorted(new, key=len, reverse=True))))
    out = {}
    for path in files_in(folder):
        try:
            lines = texts.get(path, read(path)).splitlines(keepends=True)
        except UnicodeDecodeError:
            continue
        for i, line in enumerate(lines):
            hit = next((old for old in new if old in line), None)
            if not hit:
                continue
            mark = 'نص قديم'
            if ABSENCE.search(line):
                mark = 'تأكيد غياب، ينجح بلا فحص'
            elif write:
                lines[i] = rx.sub(lambda m: next(iter(new[m[0]])) if len(new[m[0]]) == 1 else m[0], line)
                mark = 'تم تحديثه' if lines[i] != line else 'يحتاج إلى تحديث بيدك'
                out[path] = lines
            print(f'  اختبار [{mark}] {path}:{i + 1}: «{hit}»')
    return {path: ''.join(lines) for path, lines in out.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('changes'); ap.add_argument('--write', action='store_true'); ap.add_argument('--tests')
    ap.add_argument('--write-tests', metavar='TESTS')
    a = ap.parse_args()
    if a.write_tests and not a.write:
        ap.error('--write-tests يحتاج إلى --write. وللتجربة استعمل --tests.')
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
            for path, _ in found:
                for line, text, comment in places(texts[path], old):
                    print(f"    {path}:{line}{' [تعليق]' if comment else ''}: {text}")
            continue
        for path, _ in found:
            texts[path] = texts[path].replace(old, new)
    changed = [p for p in texts if texts[p] != original[p]]
    tests = update_tests(a.write_tests or a.tests, changes, texts, bool(a.write_tests) and not wrong) if a.write_tests or a.tests else {}
    if wrong:
        print(f'لم يُكتب شيء. أسطر خالف عددها: {wrong} من {len(changes)}')
        sys.exit(1)
    if a.write:
        for path, text in [(p, texts[p]) for p in changed] + list(tests.items() if a.write_tests else ()):
            with open(path, 'w', encoding='utf-8', newline='') as file:
                file.write(text)
    print(f"{'تم التعديل' if a.write else 'تجربة بلا كتابة'}. التغييرات: {len(changes)}، والملفات: {len(changed)}")


if __name__ == '__main__':
    main()
