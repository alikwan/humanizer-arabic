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
  'state' => 'مسند' ==> 'state' => 'معيّن'    إذا كان في النص نفسه => فافصل بـ==>
  # تعليق

ولنص من عدة أسطر، أو لتغيير الشفرة التي حوله، اكتب كتلة تُطابق بحروفها ومسافاتها:
  <<<
  القديم
  ===
  الجديد
  >>> x2

تُنفَّذ الأسطر بترتيبها، فابدأ بالأطول. ويطابق النص بحروفه، فيشمل ما هو جزء من كلمة أطول.
والعدد يشمل التعليقات، وإذا اختلف عدد ظهر كل موضع بسطره.
رمز الخروج 1 إذا اختلف عدد.
"""
import argparse, os, re, sys

sys.dont_write_bytecode = True      # لا يترك ملفات في مجلد المهارة
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lint_ui import A, CODE, COMMENT, LITERAL, SKIP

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
    rows = iter(enumerate(text.splitlines(), 1))
    for number, line in rows:
        line = line.strip()
        if line == '<<<':
            parts, end = [[]], None
            for _, raw in rows:
                end = re.fullmatch(r'>>>(?:\s+x(\d+))?\s*', raw)
                if end:
                    break
                if raw.strip() == '===':
                    parts.append([])
                else:
                    parts[-1].append(raw)
            if not end or len(parts) != 2 or not ''.join(parts[0]).strip() or scope is None:
                sys.exit(f'السطر {number}: اكتب @المسار أولًا، ثم الكتلة: <<< القديم === الجديد >>>، كل علامة في سطر.')
            out.append((scope, '\n'.join(parts[0]), '\n'.join(parts[1]), int(end[1] or 1), number))
            continue
        if not line or line.startswith('#'):
            continue
        if line.startswith('@'):
            scope = line[1:].strip()
            if not os.path.exists(scope):
                sys.exit(f'السطر {number}: المسار غير موجود: {scope}')
            continue
        parts = line.split(' ==> ' if ' ==> ' in line else ' => ')
        if len(parts) != 2 or not parts[0].strip() or scope is None:
            sys.exit(f'السطر {number}: اكتب @المسار أولًا، ثم «القديم => الجديد». وإذا كان في النص => فافصل بـ==>.')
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


def texts_in(change):
    """(النص، ما صار إليه، هل أُخذ من شفرة) لكل نص في التغيير. وNone لما يحتاج إلى نظر."""
    old, new = change[1], change[2]
    if LITERAL.fullmatch(old) or re.search(f'[{A}]', LITERAL.sub('', old)):      # نص خالص، لا شفرة حوله
        return [(old, new, False)]
    before, after = ([next(filter(None, m.groups()), '') for m in LITERAL.finditer(t)] for t in (old, new))
    before, after = ([t for t in side if re.search(f'[{A}]', t)] for side in (before, after))
    same = len(before) == len(after)
    # الكلمة المفردة قد تكون في اختبار شاشة أخرى، فتُذكر ولا تُبدّل.
    return [(t, after[i] if same and ' ' in t else None, True) for i, t in enumerate(before) if t not in after]


def update_tests(folder, changes, texts, write):
    """يعرض أسطر الاختبارات التي فيها نص قديم، ويحدّثها إذا طُلب. يعيد {المسار: النص الجديد}."""
    new, inner = {}, set()
    for change in changes:
        for old, to, from_code in texts_in(change):
            new.setdefault(old, set()).add(to)
            (inner.add if from_code else inner.discard)(old)
    # مرور واحد والأطول أولًا، حتى لا يُستبدل نص جديد فيه لفظ قديم. ولا يطابق جزءًا من كلمة،
    # والنص الذي يبدأ بعلامة ترقيم («. وانتهى الطلب») قد تسبقه كلمة.
    letter = re.compile(f'[{A}]')
    # وما أُخذ من شفرة لا يطابق إلا النص كله بين علامتي تنصيص، لأن ' يوم' جزء من جمل كثيرة.
    whole = lambda old: f'(?<=[\'"`«]){re.escape(old)}(?=[\'"`»])' if old in inner else (f'(?<![{A}])' if letter.match(old) else '') + re.escape(old) + (f'(?![{A}])' if letter.match(old[-1]) else '')
    rx = re.compile('|'.join(map(whole, sorted(new, key=len, reverse=True))))
    fresh = lambda m: next(iter(new[m[0]])) if len(new[m[0]]) == 1 and None not in new[m[0]] else m[0]
    out = {}
    for path in files_in(folder) if new else ():
        try:
            lines = texts.get(path, read(path)).splitlines(keepends=True)
        except UnicodeDecodeError:
            continue
        for i, line in enumerate(lines):
            hit = next((old for old in new if old in line and (old not in inner or re.search(whole(old), line))), None)
            if not hit:
                continue
            mark = 'نص قديم'
            if ABSENCE.search(line):
                mark = 'تأكيد غياب، ينجح بلا فحص'
            elif write:
                lines[i] = rx.sub(fresh, line)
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
        found, pair = [], {}
        for path in files_in(scope):
            if path not in texts:
                try:
                    texts[path] = original[path] = read(path)
                except UnicodeDecodeError:
                    continue
            pair[path] = (old, new)
            if '\n' in old + new and '\r\n' in texts[path]:      # ملف بنهايات أسطر Windows
                pair[path] = tuple(t.replace('\n', '\r\n') for t in (old, new))
            n = texts[path].count(pair[path][0])
            if n:
                found.append((path, n))
        total = sum(n for _, n in found)
        if total != expected:
            wrong += 1
            print(f'✗ السطر {number}: «{old}» في {total}، والمتوقع {expected}')
            for path, _ in found:
                for line, text, comment in places(texts[path], pair[path][0]):
                    print(f"    {path}:{line}{' [تعليق]' if comment else ''}: {text}")
            continue
        for path, _ in found:
            texts[path] = texts[path].replace(*pair[path])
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
