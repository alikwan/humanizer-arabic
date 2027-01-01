#!/usr/bin/env python3
"""فاحص نصوص الواجهة العربية.

الاستعمال:
  python3 lint_ui.py ar.json                      ملف مفاتيح مسطّح أو متداخل
  python3 lint_ui.py ar.json --en en.json         مع الأصل: يفحص المفاتيح والمتغيرات والمصطلحات والاتساق
  python3 lint_ui.py messages.po                  الأصل موجود داخل الملف
  python3 lint_ui.py strings.csv                  أعمدة: key, ar  واختياريًا en
  python3 lint_ui.py texts.txt                    نص في كل سطر
  python3 lint_ui.py app resources/views          نصوص داخل الشفرة: مجلد أو ملف PHP وBlade وVue وJS وTS وPython وHTML
  python3 lint_ui.py values-ar/strings.xml --en values/strings.xml   أندرويد

خيارات:
  --digits latn|arab|any   نظام الأرقام المعتمد (الافتراضي latn)
  --min error|warn|info    أدنى درجة يعرضها (الافتراضي warn)
  --ignore W10,I02         قواعد يتجاهلها الفاحص
  --glossary FILE          مسرد بديل، بأعمدة en,ar,accept,reject,avoid,varies
  --summary                الأعداد فقط
  --terms                  يعدّ المصطلحات المتنافسة على معنى واحد، ولا يفحص غيرها
  --words 'وكيل,وكلاء|موظف,موظفين'   يعدّ ألفاظًا تختارها: | بين المتنافسين، والفاصلة بين صيغ اللفظ. ويتكرر الخيار
  --exclude resources/views/orders   مسار يتجاهله، لتعدّ ما خارج النطاق. ويتكرر الخيار
  --dump                   يطبع كل نص عربي ومكانه، لتقرأه قبل أن تعدّل
  --lines                  يطبع أسطر الشفرة التي فيها عربية كاملةً، بلا تعليقات. فيه الجملة الموزّعة على وسوم ومتغيرات
  --json                   إخراج آلي
الرموز: P فعل مجهول، E أخطاء، W تنبيهات، I ملاحظات.
في ملف قديم كبير ابدأ بـ --summary.
رمز الخروج 1 عند وجود خطأ من درجة error.
"""
import argparse, collections, csv, io, json, os, re, sys

A = r'\u0621-\u064a\u0671-\u06d3'                # حروف عربية بلا تشكيل
DIA = re.compile(r'[\u064b-\u0652\u0670\u0640]')
B, E = rf'(?<![{A}])', rf'(?![{A}])'             # حدود الكلمة العربية
PH = re.compile(r'\$\{[^{}]*\}|\{\{[^{}]*\}\}|\{!![^{}]*!!\}|\{\$[^{}]*\}|\{[\w.\-]*\}|%\([\w.]+\)[sdfi]|%(?:\d+\$)?[sdfi@]|(?<![\w:/]):[A-Za-z_]\w*|<[^<>]+>|&[a-z]+;')
VAR = re.compile(r'\$\{[^{}]*\}|\{\{[^{}]*\}\}|\{[\w.\-]*\}|%\([\w.]+\)[sdfi]|%(?:\d+\$)?[sdfi@]|(?<![\w:/]):[A-Za-z_]\w*')
TAG = re.compile(r'</?([A-Za-z][\w-]*|\d+)\b[^<>]*>')
PLURAL_KEY = re.compile(r'[_.](zero|one|two|few|many|other)$')
RANGE = re.compile(r'^\s*(?:\{\d+\}|\[[\d*]+,\s*[\d*]+\])\s*')      # مدى Laravel الصريح: {0} أو [3,10]
LEVEL = {'info': 0, 'warn': 1, 'error': 2}
CATS = ['zero', 'one', 'two', 'few', 'many', 'other']


def bare(s):
    return DIA.sub('', s)


def norm(s):
    """للمقارنة: بلا تشكيل ولا أل التعريف ولا فراغات زائدة."""
    s = re.sub(r'\s+', ' ', bare(s)).strip(' .:…')
    return ' '.join(re.sub(r'^ال(?=..)', '', w) for w in s.split(' '))


MASDAR = ('إنشاء|إضافة|تعديل|تحرير|حذف|حفظ|عرض|إدارة|إرسال|طباعة|تصدير|استيراد|تحديث|إزالة|إلغاء|'
          'اعتماد|رفض|ترحيل|تنزيل|رفع|مراجعة|تتبع|متابعة|تفعيل|تعطيل|تخصيص|تعيين|إسناد|مشاركة|نسخ')
IMPER = ('احفظ|احذف|أضف|عدّل|عدل|أنشئ|أرسل|اطبع|صدّر|صدر|استورد|أكد|ألغ|أغلق|افتح|ابحث|ارفع|نزّل|نزل|'
         'اعتمد|ارفض|حدّث|حدث|طبّق|طبق')
MASC = ('حفظ|حذف|إرسال|إنشاء|تعديل|تحديث|تسجيل|ترحيل|اعتماد|رفض|إلغاء|تصدير|استيراد|رفع|تنزيل|إسناد|نقل|تأكيد|'
        'تفعيل|تعطيل|إغلاق|إقفال|فتح|استلام|تسليم|دفع|شحن|تغيير|نسخ|دمج|ربط|تعيين|إيقاف|تعليق')
FEM = 'إضافة|موافقة|طباعة|إزالة|أرشفة|مزامنة|استعادة|معالجة|مشاركة|تسوية|مطابقة|إعادة|كتابة|قراءة|زيادة'
SPELL = {
    'انشاء': 'إنشاء', 'اضافة': 'إضافة', 'الغاء': 'إلغاء', 'اعادة': 'إعادة', 'ارسال': 'إرسال', 'ادخال': 'إدخال',
    'اعدادات': 'إعدادات', 'اشعار': 'إشعار', 'اشعارات': 'إشعارات', 'اجمالي': 'إجمالي', 'ايصال': 'إيصال',
    'اغلاق': 'إغلاق', 'ادارة': 'إدارة', 'ازالة': 'إزالة', 'ايراد': 'إيراد', 'ايرادات': 'إيرادات',
    'ايقاف': 'إيقاف', 'اكمال': 'إكمال', 'ارجاع': 'إرجاع', 'اجراء': 'إجراء', 'اجازة': 'إجازة',
    'الى': 'إلى', 'او': 'أو', 'إسم': 'اسم', 'إستلام': 'استلام', 'إستيراد': 'استيراد', 'إختيار': 'اختيار',
    'إستخدام': 'استخدام', 'إسترداد': 'استرداد', 'إستحقاق': 'استحقاق', 'إشتراك': 'اشتراك', 'إتصال': 'اتصال',
    'إعتماد': 'اعتماد', 'إختر': 'اختر', 'قائمه': 'قائمة', 'فاتوره': 'فاتورة', 'هذة': 'هذه', 'شئ': 'شيء',
    'مسئول': 'مسؤول', 'المسئول': 'المسؤول', 'لاكن': 'لكن', 'إنتهاء': 'انتهاء', 'امر': 'أمر', 'اي': 'أي',
}
SPELL_RE = re.compile(B + r'(?!واو' + E + r')(و|ف|ب|ل|ك)?(ال)?(' + '|'.join(sorted(map(re.escape, SPELL), key=len, reverse=True)) + ')' + E)

# ألفاظ لا تأتي في الفصحى، فلا تُضف إليها ما يحتمل المعنيين، مثل «مالك» و«راح» و«بس».
DIALECT = ('مو|شلون|هسه|هسة|اللي|ويا|وياك|وياه|تكدر|نكدر|يكدر|تگدر|يدز|تدز|ندز|هاي|هواي|شكد|ليش|شنو|وين|اكو|ماكو|'
           'منو|تخليك|يخليك|تخلينا|بيها|عدنا|عدكم|نلقى|هيك|شو|بدك|بدنا|عشان|علشان|مش|دلوقتي|ازاي|إزاي|كده')
# (الرمز، الدرجة، النمط، الرسالة) والأنماط تعمل على نص بلا تشكيل
RULES = [
    ('E01', 'error', rf'[{A}]\s*[,;?]', 'علامة ترقيم لاتينية بعد نص عربي. استعمل ، أو ؛ أو ؟'),
    ('E02', 'error', rf'(?<!\S)و\s+(?=[^\sA-Za-z])', 'واو العطف منفصلة. ألصقها بما بعدها.'),
    ('E03', 'error', r'\S\s+[،؛؟]', 'فراغ قبل علامة الترقيم.'),
    ('E05', 'error', B + r'(?:و|ف)?لا يجب' + E, '«لا يجب» تنفي الوجوب ولا تنهى. للنهي: «لا تحذف». ولنفي الوجوب: «لا يلزم».'),
    ('W02', 'warn', r'(?<!لم )' + B + r'(?:و|ف|س|ل)?(?:يتم|تتم|سيتم|ستتم)' + E, '«يتم» لسلوك متكرر. اجعل الشيء فاعلًا: «يتغيّر السعر تلقائيًا». وللحدث المكتمل: «تم تحديث السعر».'),
    ('P04', 'error', B + r'(?:من قبل|من طرف|من جانب)\s+(?=\S)', 'إن كانت بمعنى by فابدأ بالفاعل: «وافق المدير» بدل «تمت الموافقة من قبل المدير».'),
    ('E13', 'error', B + rf'(?:و)?تمت\s+(?:{MASC})' + E, '«تمت» مع مصدر مذكر. الصواب: «تم حفظ»، «تم حذف».'),
    ('W28', 'warn', B + rf'(?:و)?تم\s+(?:ال)?(?:{FEM})' + E, 'المصدر مؤنث، والأفصح «تمت»: تمت الإضافة، تمت الموافقة.'),
    ('W29', 'warn', B + rf'(?:إذا|عند|بعد أن|حال|حالة|لو|كلما|عندما)\s+(?:تم|تمت)' + E, '«تم» داخل شرط. اكتب: «فعّل الخيار لإخفاء السعر».'),
    ('W30', 'warn', B + r'(?:تم|تمت)' + E + r'.{3,}(?<!«)' + B + r'(?:و)?(?:تم|تمت)' + E, '«تم» مكررة. مرة واحدة تكفي: «تم حفظ الفاتورة وإرسالها».'),
    ('I07', 'info', rf'^(?:تم|تمت)\s+ال(?:{MASC}|{FEM})[.!]?$', 'سمِّ الكيان: «تم حفظ الفاتورة».'),
    ('W01', 'warn', B + r'(?:و|ف|س)?(?:قم|قام|قامت|يقوم|تقوم|القيام|بالقيام)\s+(?:\ue000\s+)?ب(?!(?:ه|ها|هم|هما)' + E + ')', 'فعل مساعد زائد. استعمل الفعل نفسه: «اختر» بدل «قم باختيار».'),
    ('W03', 'warn', B + r'بنجاح' + E, '«بنجاح» حشو بعد «تم». يكفي: «تم حفظ الفاتورة».'),
    ('W05', 'warn', B + r'(?:ال)?خاصة?\s+(?:بك|بكم|بي|بنا)' + E, '«الخاص بك» حشو. استعمل الضمير المتصل أو احذفه.'),
    ('W07', 'warn', B + r'(?:بشكل|بصورة|بطريقة|على أساس)\s+\S', 'استعمل الحال أو أعد الصياغة: «تلقائيًا» بدل «بشكل تلقائي».'),
    ('W08', 'warn', r'هل (?:أنت|انت) متأكد|هل تريد (?:بالتأكيد|حقا)', 'سؤال مترجم. اسأل بالمصدر والكيان: «حذف الفاتورة؟»'),
    ('W09', 'warn', B + r'(?:فشل|فشلت) في' + E, '«تعذّر الاتصال» بدل «فشل في الاتصال».'),
    ('W10', 'warn', B + r'(?:يرجى|الرجاء|برجاء|نرجو|من فضلك)' + E, 'تلطّف زائد في النظام. استعمل فعل الأمر مباشرة.'),
    ('W11', 'warn', B + rf'(?:ال)?(?:{MASDAR})\s+(?:و|أو )(?:{MASDAR})\s+ال', 'مضافان لمضاف إليه واحد: «إنشاء الفواتير وتعديلها».'),
    ('W12', 'warn', rf'[{A}]\s?/\s?(?:ي|ة|ين|ات|ها)' + E + r'|\((?:ة|ات|ين|ون|ي)\)', 'صيغة مشطورة. اختر صيغة محايدة أو صيغ العدد.'),
    ('W13', 'warn', r'(?:يوم|سجل|عنصر|ملف|مستند|شهر|ساعة)\s?/\s?(?:ال)?(?:أيام|سجلات|عناصر|ملفات|مستندات|أشهر|ساعات)', 'مفرد/جمع. استعمل صيغ العدد الست.'),
    ('W14', 'warn', r'حدث خطأ(?: ما)?[.!…]*$|حدث خطأ ما', 'خطأ عام. سمِّ ما تعذّر وما العمل.'),
    ('W23', 'warn', B + r'(?:و|ف)?(?:سوف|سأقوم|سنقوم|سيقوم|ستقوم)' + E, 'المضارع أوضح من المستقبل: «يصل الإشعار» بدل «سوف يصل».'),
    ('W24', 'warn', B + r'(?:من أجل أن|قادر على|غير قادر على|في هذا الوقت|لقد|حيث أن)' + E, 'عبارة زائدة. اختصر: «لـ»، «تستطيع»، «تعذّر»، «الآن».'),
    ('W25', 'warn', r'(?:اضغط|انقر|إضغط) هنا', 'الرابط لا يكشف وجهته. سمِّها: «شروط الاسترجاع».'),
    ('W26', 'warn', B + r'(?:ما لم|باستثناء|إلا إذا)' + E + r'.*' + B + r'(?:لا|لن|لم|ليس)' + E, 'شرط منفي قبل الفكرة. ابدأ بالمطلوب: «احفظ الفاتورة قبل طباعتها».'),
    ('W27', 'warn', B + r'لقد (?:أدخلت|اخترت|نسيت)|(?:أدخلت|إدخالك) .*(?:خاطئ|خطأ|غير صحيح)', 'صياغة تلوم المستخدم: «هذا الرقم غير صحيح».'),
    ('W15', 'warn', B + rf'عملية\s+(?:ال)?(?:{MASDAR})' + E, '«عملية» زائدة: «الحذف» بدل «عملية الحذف».'),
    ('W16', 'warn', B + r'(?:ل|ب|ك|إل)ـ?\s+(?=\ue000)|ـ\s*(?=\ue000)', 'حرف جر معلّق قبل متغير. أدخل اسمًا: «للعميل {name}».'),
    ('W17', 'warn', r'[يت]لعب \S*\s*دور|في متناول يد|على مدار الساعة|بغض النظر عن|تجربة (?:سلسة|فريدة|متكاملة)', 'عبارة منقولة أو دعائية.'),
    ('W33', 'warn', r'[\U0001F300-\U0001FAFF\u2600-\u2712\u2718-\u27BF]', 'رمز تعبيري في نص نظام. استعمل أيقونة الواجهة، أو احذفه.'),
    ('W34', 'warn', r'^(?:عذرا|عفوا|أوبس|نأسف|رائع|مبروك|أحسنت)' + E, 'انفعال قبل الخبر. ابدأ بما حدث: «تعذّر حفظ الفاتورة».'),
    ('W35', 'warn', B + r'بواسطة\s+(?=\ue000)', '«بواسطة» ترجمة by. اجعلها تسمية ثم الفاعل: «آخر تعديل: {user}».'),
    ('W36', 'warn', B + r'(?:تحديد|تعيين|تعليم|وضع علامة|إغلاق)\s+(?:\S+\s+){0,2}ك(?:محلول|مقروء|مزعج|مدفوع|مكتمل|منجز|مرفوض|مهم|رئيسي|افتراضي|مفضل|غير)', 'ترجمة Mark as. سمِّ الفعل: «حل التذكرة» بدل «تحديد كمحلولة».'),
    ('W37', 'warn', rf'^\+\s*[{A}]', 'علامة + مكتوبة في نص الزر. استعمل أيقونة: «عميل جديد».'),
    ('W38', 'warn', rf'[{A}»)]\s*—\s*[{A}«(]', 'شرطة تفصل جملتين. استعمل نقطة أو فاصلة، ونقطتين في العنوان.'),
    ('W39', 'warn', B + rf'[وف]?(?:{DIALECT})' + E, 'لفظ عامي. إن كان المستوى فصحى فبدّله، وإن كان لهجة فلتكن في الصفحة كلها.'),
    ('I01', 'info', r'!', 'علامة تعجب. نادرًا ما تلزم في نظام عمل.'),
    ('I03', 'info', B + r'(?:غير صالحة?|قيمة غير صحيحة)' + E, 'قل ما المطلوب: «أدخل مبلغًا أكبر من صفر».'),
    ('I04', 'info', B + r'(?:تمكين|يمكنك من)' + E, '«تفعيل» أوضح لتشغيل خاصية.'),
]
RULES = [(c, l, re.compile(p), m) for c, l, p, m in RULES]
# ---------- كشف الفعل المبني للمجهول (يعتمد على التشكيل الظاهر) ----------
D_ = r'[\u064b-\u0652\u0670]'
WORD = re.compile(rf'[{A}\u064b-\u0652\u0670]+')
PERF = set('حفظ حذف رحل سجل أرسل أنشئ أسند نقل رفض قبل أضيف عدل ألغي صدر طبع فتح أغلق أقفل دفع سدد نشر حدث حمل رفع نزل فعل عطل وجد كتب ترجم ولد بني قرئ فهم جمع خصم حسب أعيد أزيل أدخل أخفي عين وصل بيع قيل طلب منح منع سمح ذكر علق أنهي بدل حصل أكد نبه حجز نفذ أهمل أخذ عرض حجب جهز فحص قفل شغل شطب دعي'.split())
IMPF1 = set('حذف حفظ عرض نقل دفع فتح قبل رفض طبع سمح منع نصح ذكر كتب عرف ضاف عاد تاح دار باع قال حسب خصم رفع جمع قرا قرأ قصد طلب فهم نقص لغى منح وجد جرى عمل شحن غلق قفل نشر صدر نسخ عد قص سال فحص لمس زال مس ؤخذ بحث سحب عكس مسح قاس شطب ضبط ربط حجز رد ترك'.split())
ACTIVE_U = set('يمكن تمكن يمكنك تمكنك يمكنه'.split())
NOUN_U = set('أخرى أولى أسبوع أجرة أفق حكم بعد نسخة دفعة كل قرب عمر عمق شكرا خطوة صورة حدود رقعة نقطة فرصة مدة'.split())


def passive_words(text):
    """يعيد (مؤكد، محتمل) من الأفعال المجهولة المشكّلة في النص."""
    sure, maybe = [], []
    for w in WORD.findall(text.replace('\u0640', '')):
        s = w
        if re.match(r'[وف]\u064e?(?=[\u0621-\u064a])', s) and not re.match(r'[وف]\u064f', s) and '\u064f' in s[2:4]:
            s = re.sub(r'^[وف]\u064e?', '', s)
        s = re.sub(r'^س\u064e?(?=[يتن]\u064f)', '', s)
        s = re.sub(r'^ال', '', s) if s != w and s.startswith('ال') else s
        k = bare(s)
        if '\u064f' not in s or len(k) < 3 or s.startswith(('م', 'ال', 'لل')) or k in NOUN_U or k in ACTIVE_U:
            continue
        stem = re.sub(r'(?:ت|ا|وا|ها|ه|ون)$', '', k)
        if re.match(r'[يتن]\u064f', s) and k[1:2] != '':
            body = k[1:]
            core = re.sub(r'(?:ها|هم|ه|ون|وا|ان)$', '', body) if len(body) > 3 else body
            tail_fatha = '\u064e' in s and '\u0650' not in s
            if k in PERF or stem in PERF or (body[0] == 'ت' and len(body) > 3 and not re.match('تي|تقن|تلف', body)) or body.startswith('ست') or (len(body) >= 3 and body[1] == 'ت') or tail_fatha or core in IMPF1 or body in IMPF1:
                sure.append(w)
            elif '\u0650' not in s:
                maybe.append(w)
        elif re.match(r'ا(?:س)?[\u0621-\u064a]?ت\u064f|اخت\u064f|ا[\u0621-\u064a]ت\u064f', s):
            sure.append(w)
        elif re.match(r'[\u0621-\u064a]\u064f', s):
            if k in PERF or stem in PERF or re.match(r'[\u0621-\u064a]\u064f[\u0621-\u064a](?:\u0651?\u0650|\u0650\u0651?)', s):
                sure.append(w)
    return sure, maybe


COUNT = re.compile(r'(:count\b|\{\{?\s*(?:\$?(?:\w+->)*\w*(?:count|num(?!ber)|total|qty|days?|hours?|minutes?)\w*|n)\s*\}?\}|%\(\w*(?:count|num(?!ber)|total|days?)\w*\)[sd]|%d)\s+(?!دينار|دولار|ريال|درهم|كغم|يورو|(?:كما|فقط|على|إلى|منها|لكل|حتى|بعد|قبل|عند)(?![' + A + r']))([' + A + r']{3,})', re.I)


# «يرسل النظام…»، «لا يحفظه النظام». و«تنبيه تشغيل النظام» ليس منها.
ACTOR = re.compile(r'(?<!\w)[وفل]{0,2}(?:ي[' + A + r']{2,8}|(?:أنشأ|ألغى|ألغا|أغلق|أوقف|أرسل|أضاف|أخرج|أعاد)(?:ها?|هم)?) النظام(?!\w)')


# ---------- قراءة الملفات ----------
def flat(o, p=''):
    if isinstance(o, dict):
        for k, v in o.items():
            if not str(k).startswith('@'):
                yield from flat(v, f'{p}.{k}' if p else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from flat(v, f'{p}[{i}]')
    elif isinstance(o, str):
        yield p, o


def read_po(text):
    out, cur, field = [], {}, None
    def push():
        if cur.get('msgid'):
            forms = [v for k, v in sorted(cur.items()) if k.startswith('msgstr')]
            name = (cur['msgctxt'] + ' | ' if cur.get('msgctxt') else '') + cur['msgid'][:70]
            if 'msgid_plural' in cur:
                # الأصل المفرد لا يقابل الأشكال الستة، فالمقارنة بصيغة الجمع.
                forms += [''] * (6 - len(forms))
                out.extend((f'{name}.{c}', cur['msgid_plural'], f) for c, f in zip(CATS, forms))
            else:
                out.append((name, cur['msgid'], forms[0] if forms else ''))
    for line in text.splitlines() + ['']:
        line = line.strip()
        if line.startswith('#') and not line.startswith('#~'):
            continue
        if not line or line.startswith('#~'):
            push(); cur, field = {}, None
            continue
        m = re.match(r'(msgctxt|msgid_plural|msgid|msgstr(?:\[\d\])?)\s+(".*")$', line)
        if m:
            if m[1] in ('msgid', 'msgctxt') and any(k.startswith('msgstr') for k in cur):
                push(); cur = {}
            field = m[1]; cur[field] = json.loads(m[2], strict=False)
        elif line.startswith('"') and field:
            cur[field] += json.loads(line, strict=False)
    return out


def read_android(raw):
    import xml.etree.ElementTree as ET
    if '<!DOCTYPE' in raw or '<!ENTITY' in raw:
        sys.exit('ملف strings.xml فيه DOCTYPE أو ENTITY. احذفهما ثم أعد الفحص.')
    text = lambda e: (e.text or '') + ''.join(ET.tostring(c, encoding='unicode') for c in e)
    for e in ET.fromstring(raw.encode('utf-8')):
        if e.tag == 'string':
            yield e.get('name', ''), text(e)
        else:
            for i, item in enumerate(e.findall('item')):
                yield f"{e.get('name', '')}.{item.get('quantity') or i}", text(item)


CODE = ('.php', '.vue', '.svelte', '.js', '.jsx', '.ts', '.tsx', '.py', '.html', '.twig')
SKIP = {'vendor', 'node_modules', 'storage', 'dist', 'build', 'tests', 'test', '__tests__', '__pycache__'}
COMMENT = re.compile(r'\{\{--.*?--\}\}|<!--.*?-->|/\*.*?\*/|(?:(?<=\s)|^)//[^\n]*', re.S | re.M)
LITERAL = re.compile(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`([^`]*)`")
TAG_TEXT = re.compile(r'(?<![=-])>((?:[^<>]|(?<=[=-])>)*)(?=<)')      # => و-> ليسا نهاية وسم
BLADE = re.compile(r'@(?:end)?(?:if|else|elseif|unless|isset|empty|for|foreach|forelse|switch|case|break|default|auth|guest|can|php|csrf)\b(?:\s*\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))?')
SCRIPT = re.compile(r'[;<>]|=>|->|\|\||\b(?:const|let|return|function|null)\b')


def read_code(path):
    """النصوص العربية داخل الشفرة: ما بين علامات التنصيص، وما بين وسوم القوالب."""
    with open(path, encoding='utf-8', errors='replace') as file:
        raw = file.read()
    raw = COMMENT.sub(lambda m: re.sub(r'[^\n]', ' ', m[0]), raw)
    found, covered = [], []

    def keep(m, text):
        text = ' '.join(BLADE.sub(' ', text).split())
        if not re.search(f'[{A}]', text) or SCRIPT.search(PH.sub('', text)):
            return False
        # الكلمات المفتاحية لمحركات البحث تفصلها فاصلة لاتينية، ولا يراها الزائر.
        if 'keywords' not in raw[max(0, m.start() - 40):m.start()]:
            found.append((m.start(), text))
        return True

    # في ملفات الشفرة الخالصة < و> مقارنة لا وسم. وفي القوالب قد تكون مقارنة أيضًا،
    # فلا يُخفي ما رُفض منها نصًّا بين علامتي تنصيص داخله.
    if not path.endswith(('.js', '.ts', '.py')):
        covered = [m.span(1) for m in TAG_TEXT.finditer(raw) if keep(m, m[1])]
    inside = iter(covered + [(len(raw) + 1, len(raw) + 1)])
    start, end = next(inside)
    for m in LITERAL.finditer(raw):
        while end < m.start():
            start, end = next(inside)
        if not start <= m.start() < end:
            keep(m, next(g for g in m.groups() if g is not None))
    return [(f'{path}:{raw.count(chr(10), 0, at) + 1}', '', text) for at, text in sorted(found)]


def read_lines(path):
    """أسطر الشفرة التي فيها عربية كاملةً، بلا تعليقات ولا أصناف CSS."""
    with open(path, encoding='utf-8', errors='replace') as file:
        raw = COMMENT.sub(lambda m: re.sub(r'[^\n]', ' ', m[0]), file.read())
    for i, line in enumerate(raw.split('\n'), 1):
        if re.search(f'[{A}]', line):
            yield i, ' '.join(re.sub(r'\s:?class="[^"]*"', '', line).split())


EXCLUDED = []


def excluded(path):
    path = os.path.normpath(path)
    return any(path == e or path.startswith(e + os.sep) for e in EXCLUDED)


def code_files(path):
    """ملفات الشفرة في مجلد أو ملف، عدا المستثنى."""
    if os.path.isdir(path) and not excluded(path):
        for folder, dirs, files in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith('.'))
            yield from (os.path.join(folder, n) for n in sorted(files)
                        if n.endswith(CODE) and not excluded(os.path.join(folder, n)))
    elif path.endswith(CODE) and not excluded(path):
        yield path


def load(path, en_path=None):
    if excluded(path):
        return []
    if os.path.isdir(path) or path.endswith(CODE):
        return [e for name in code_files(path) for e in read_code(name)]
    ext = os.path.splitext(path)[1].lower()
    raw = open(path, encoding='utf-8-sig').read()
    if ext in ('.po', '.pot'):
        return read_po(raw)
    if ext in ('.json', '.arb'):
        data = dict(flat(json.loads(raw)))
    elif ext in ('.yml', '.yaml'):
        import yaml
        data = dict(flat(yaml.safe_load(raw)))
    elif ext == '.xml':
        data = dict(read_android(raw))
    elif ext == '.csv':
        rows = list(csv.DictReader(io.StringIO(raw)))
        if not rows or 'ar' not in rows[0]:
            sys.exit('ملف CSV يحتاج عمودًا اسمه ar.')
        return [(r.get('key') or r.get('en') or str(i), r.get('en') or '', r['ar'] or '') for i, r in enumerate(rows, 2)]
    else:
        return [(f'سطر {i}', '', l.strip()) for i, l in enumerate(raw.splitlines(), 1) if l.strip()]
    en = {k: v for k, _, v in load(en_path)} if en_path else {}
    # صيغة العدد التي ليست في الأصل تُقابَل بصيغة other.
    source = lambda k: en.get(k) or en.get(PLURAL_KEY.sub(lambda m: m[0][0] + 'other', k), '')
    return [(k, source(k), v) for k, v in data.items()]


def check_keys(path, en_path):
    """المفاتيح الناقصة والزائدة، ولواحق العدد لا تُحسب زائدة."""
    ar, en = ({k: v for k, _, v in load(p)} for p in (path, en_path))
    base = lambda keys: {PLURAL_KEY.sub('', k) for k in keys}
    out = [{'rule': 'E15', 'level': 'error', 'key': k, 'text': en[k], 'message': 'مفتاح ناقص في الملف العربي.'}
           for k in en if en[k].strip() and k not in ar and PLURAL_KEY.sub('', k) not in base(ar)]
    return out + [{'rule': 'W31', 'level': 'warn', 'key': k, 'text': ar[k], 'message': 'مفتاح ليس في الأصل. تحقق من اسمه.'}
                  for k in ar if PLURAL_KEY.sub('', k) not in base(en)]


# ---------- الفحص ----------
ICU = re.compile(r'\{\s*(\w+)\s*,\s*(plural|selectordinal|select)\s*,')


def split_icu(s):
    """يعيد (نصوص الفروع، الفئات الناقصة) لرسالة ICU فيها plural."""
    m = ICU.search(s)
    if not m:
        return [s], None
    i, depth, name, parts, cats, start = m.end(), 0, '', [s[:m.start()]], [], 0
    while i < len(s):
        ch = s[i]
        if ch == '{':
            if depth == 0:
                cats.append(name.strip().split()[-1] if name.strip() else ''); start = i + 1
            depth += 1
        elif ch == '}':
            if depth == 0:
                break
            depth -= 1
            if depth == 0:
                parts.append(s[start:i]); name = ''
        elif depth == 0:
            name += ch
        i += 1
    parts.append(s[i + 1:])
    have = set(cats) | {{'=0': 'zero', '=1': 'one', '=2': 'two'}.get(c, c) for c in cats}
    return [p for p in parts if p.strip()], [c for c in CATS if c not in have] if m[2] == 'plural' else []


def split_pipe(ar, en):
    """يعيد (نصوص الأشكال، هل العدد ناقص) لنص Laravel المفصول بعلامة |، أو None."""
    if '|' not in ar and '|' not in en or not (re.search(r':count\b', en + ar) or RANGE.match(en) or RANGE.match(ar)):
        return None
    parts = ar.split('|')
    return [RANGE.sub('', p) for p in parts], not RANGE.match(ar) and len(parts) != 6


def variables(s):
    """أسماء المتغيرات، ومنها متغير العدد في رسائل ICU."""
    parts, _ = split_icu(s)
    m = ICU.search(s)
    names = {v for p in parts for v in VAR.findall(p)}
    return names | {'{' + m[1] + '}'} if m else names


def counted_by_code(entries):
    """نصوص عددها متغير، وبجانبها في الملف صيغة أخرى للاسم نفسه. الشفرة تختار بينها."""
    root = lambda w: re.sub('[اأإآويىةهءئؤ]', '', w)
    groups, out = collections.defaultdict(list), set()
    for key, _, ar in entries:
        at, m = re.search(r'^(.*):(\d+)$', key), COUNT.search(bare(ar))
        if at and m:
            groups[at[1], bare(ar)[:m.start(2)]].append((int(at[2]), m[2], key, ar))
    for forms in groups.values():
        for line, noun, key, ar in forms:
            if any(noun != other and abs(line - near) <= 3 and root(noun) and root(other)
                   and (root(noun).startswith(root(other)) or root(other).startswith(root(noun)))
                   for near, other, *_ in forms):
                out.add((key, ar))
    return out


def check(entries, gloss, digits, ignore):
    found = []
    def add(code, lvl, key, text, msg):
        if code not in ignore:
            found.append({'rule': code, 'level': lvl, 'key': key, 'text': text, 'message': msg})
    by_en, by_ar = collections.defaultdict(set), collections.defaultdict(set)
    arabic = actor = 0
    chosen = counted_by_code(entries)
    tanween = collections.Counter()
    groups = collections.defaultdict(dict)
    for key, en, ar in entries:
        m = PLURAL_KEY.search(key)
        if m:
            groups[key[:m.start()]][m[1]] = ar
    # «other» وحدها قد تكون مفتاحًا عاديًا، فلا تُعدّ المجموعة عددًا إلا مع «one» أو صيغة أخرى.
    groups = {k: v for k, v in groups.items() if 'other' in v and len(v) > 1}
    for base, forms in groups.items():
        missing = [c for c in CATS if not forms.get(c, '').strip()]
        if len(missing) == 6:
            add('W32', 'warn', base, '', 'نص غير مترجم.')
        elif missing:
            add('E06', 'error', base, ' | '.join(filter(None, forms.values())), 'صيغ عدد ناقصة: ' + '، '.join(missing))
    for key, en, ar in entries:
        if not re.search(f'[{A}]', ar):
            latin = re.search(r'[a-z]{3,}', PH.sub('', ar)) and not re.search(r'://|@\w', ar)
            if not ar.strip() and PLURAL_KEY.sub('', key) in groups:
                continue
            if (not ar.strip() and en.strip()) or (latin and (not en or ar.strip() == en.strip())):
                add('W32', 'warn', key, ar or en, 'نص غير مترجم. دعه إن كان اسم منتج أو رمزًا.')
            continue
        arabic += 1
        actor += bool(ACTOR.search(bare(ar)))
        plural_form = PLURAL_KEY.sub('', key) in groups and PLURAL_KEY.search(key)
        parts, missing = split_icu(ar)
        if missing:
            add('E06', 'error', key, ar, 'صيغ عدد ناقصة: ' + '، '.join(missing))
        pipe = split_pipe(ar, en)
        if pipe:
            parts, short = pipe
            missing = []
            if short:
                add('E06', 'error', key, ar, f'{len(parts)} من صيغ العدد الست بين علامات |.')
        for part in parts:
            plain = bare(PH.sub('\ue000', part)).strip()
            for code, lvl, rx, msg in RULES:
                if rx.search(plain):
                    add(code, lvl, key, part, msg)
            if re.search(B + r'(?:يمكن|يجب|قبل|بعد|تريد|يجوز)\s+ان' + E, plain):
                add('E08', 'error', key, part, 'إملاء: «ان» ← «أن»')
            for m in SPELL_RE.finditer(plain):
                add('E08', 'error', key, part, f'إملاء: «{m[0]}» ← «{(m[1] or "") + (m[2] or "") + SPELL[m[3]]}»')
            if missing is None and not plural_form:
                m = COUNT.search(bare(part))
                if m and (key, ar) in chosen:
                    pass
                elif m:
                    add('E07', 'error', key, part, f'عدد متغير قبل «{m[2]}» بصيغة واحدة. استعمل الصيغ الست أو «عدد …: {{n}}».')
                elif en and re.search(rf'(?:{VAR.pattern})\s+[{A}]{{3,}}', bare(part)) and re.search(r'(?:%s|%d|\{\w*\}|%\(\w+\)[sd])\s+(?:day|record|item|invoice|file|order|document|minute|hour|month|lead|deal|customer|product|row|entr)\w*s\b', en, re.I):
                    add('E07', 'error', key, part, 'عدد متغير بصيغة واحدة. استعمل الصيغ الست أو «عدد …: {n}».')
            sure, maybe = passive_words(PH.sub(' ', part))
            if sure:
                add('P01', 'error', key, part, f"فعل مجهول: {'، '.join(sure)}. للمكتمل: «تم حفظ الفاتورة». ولغيره فعل لازم أو اسم: «يصل الإشعار»، «إرسال تلقائي».")
            if maybe:
                add('P05', 'info', key, part, f"قد يكون مجهولًا: {'، '.join(maybe)}. تأكد من فاعله.")
            tanween['ًا'] += len(re.findall('\u064b\u0627', part)); tanween['اً'] += len(re.findall('\u0627\u064b', part))
        if re.search('[\u06cc\u06a9]', ar) and not re.search('[\u067e\u0686\u06af\u0698]', ar):
            add('E14', 'error', key, ar, 'ی أو ک فارسية داخل نص عربي. حوّلهما إلى ي وك، وإلا تعطّل البحث.')
        nums = PH.sub('', ar)
        has_l, has_a = re.search(r'[0-9]', nums), re.search(r'[٠-٩]', nums)
        if has_l and has_a:
            add('E04', 'error', key, ar, 'نظاما أرقام في نص واحد.')
        elif (digits == 'latn' and has_a) or (digits == 'arab' and has_l):
            add('E04', 'error', key, ar, f'أرقام خارج النظام المعتمد ({digits}).')
        # مسار الملف ليس مفتاحًا: «Actions/…» لا تعني زرًّا.
        low = '' if re.search(r':\d+$', key) else key.lower()
        if re.search(r'(button|btn|action|cta|submit)', low.split(' | ')[-1]) and not en:
            if re.match(rf'(?:{IMPER}){E}', bare(ar)):
                add('W18', 'warn', key, ar, 'زر بفعل أمر. في الأنظمة الداخلية استعمل المصدر.')
            if ar.rstrip().endswith('.'):
                add('W19', 'warn', key, ar, 'نقطة في آخر زر.')
        if en:
            segments = lambda s: ' '.join(RANGE.sub('', p) for p in s.split('|')) if pipe else s
            a, b = variables(segments(en)), variables(segments(ar))
            # صيغ المفرد والمثنى تستغني عن الرقم: «فاتورة واحدة».
            if a - b if plural_form and plural_form[1] in ('few', 'many', 'other') else (b - a if plural_form else a ^ b):
                add('E09', 'error', key, ar, f'متغيرات مختلفة عن الأصل: {sorted(a ^ b)}')
            if not plural_form and collections.Counter(TAG.findall(en)) != collections.Counter(TAG.findall(ar)):
                add('E16', 'error', key, ar, 'وسوم مختلفة عن الأصل.')
            g = gloss.get(en.strip().rstrip(':').lower())
            n = norm(ar)
            if g:
                if n in g['reject'] and g['varies']:
                    add('W22', 'warn', key, ar, f"«{en.strip()}» تتغير بالسياق. تحقق: المعتاد «{g['ar']}». {g['note']}".strip())
                elif n in g['reject']:
                    add('E10', 'error', key, ar, f"معنى خاطئ لـ «{en.strip()}». المعتمد: {g['ar']}")
                elif n in g['avoid']:
                    add('W21', 'warn', key, ar, f"مفهومة، لكن المعتمد لـ «{en.strip()}»: {g['ar']}")
                elif n != norm(g['ar']) and n not in g['accept']:
                    add('I06', 'info', key, ar, f"يخالف المسرد لـ «{en.strip()}»: {g['ar']}")
            if len(en.split()) <= 3 and not VAR.search(en):
                by_en[en.strip().lower()].add(ar.strip()); by_ar[n].add(en.strip())
    for en, ars in by_en.items():
        if len({norm(a) for a in ars}) > 1:
            add('W20', 'warn', en, ' / '.join(sorted(ars)), 'أصل واحد بأكثر من ترجمة. وحّدها أو افصل المعنيين بسياق.')
    pairs = [('upload', 'download'), ('delete', 'archive'), ('cancel', 'delete'), ('save', 'submit'), ('edit', 'refresh'),
             ('role', 'permissions'), ('payment', 'batch'), ('discount', 'debit'), ('inventory', 'stock count'), ('enable', 'enabled')]
    for ar, ens in by_ar.items():
        low = {e.lower() for e in ens}
        for x, y in pairs:
            if x in low and y in low:
                add('E11', 'error', f'{x} / {y}', ar, 'معنيان مختلفان بكلمة واحدة.')
    if actor >= 5 and actor > arabic / 100:
        add('W40', 'warn', '(الملف)', f'{actor} من {arabic}', '«النظام» فاعل في نصوص كثيرة: «يرسل النظام الإشعار». أبقه حيث يلتبس الفاعل، واكتب في غيره: «يصل الإشعار». ولا تبدّله بجملة بلا فعل.')
    if min(tanween.values() or [0]) and len(tanween) == 2:
        add('I02', 'info', '(الملف)', f"ًا ×{tanween['ًا']}، اً ×{tanween['اً']}", 'موضع التنوين غير موحّد. وحّده على الغالب في المشروع، وفي مشروع جديد قبل الألف «ًا».')
    return found, arabic


def rivals(entries, rows):
    """معانٍ في المسرد استُعمل لها لفظان أو أكثر، وعدد النصوص لكل لفظ. لا يعدّ الجموع."""
    texts = [bare(ar) for _, _, ar in entries]
    out, seen = [], set()
    for r in rows:
        words = [r['ar']] + [x for c in ('accept', 'avoid', 'iraq') for x in (r.get(c) or '').split('|')]
        counts = {}
        # التأنيث والتنوين و«تم …» صيغ للفظ واحد، لا ألفاظ متنافسة.
        for w in dict.fromkeys(norm(x) for x in words if x.strip() and not x.startswith('تم')):
            body = r'\s+(?:ال)?'.join(map(re.escape, w.split(' ')))
            rx = re.compile(B + r'[وف]?(?:[بك]?(?:ال)?|لل?)' + body + E)
            n = sum(bool(rx.search(x)) for x in texts)
            stem = re.sub(r'[ةا]$', '', w)
            if n > 1 and not any(stem == re.sub(r'[ةا]$', '', o) or set(w.split()) > set(o.split()) for o in counts):
                counts[w] = n
        if len(counts) > 1 and frozenset(counts) not in seen:
            seen.add(frozenset(counts))
            out.append((r['en'], sorted(counts.items(), key=lambda c: -c[1])))
    return sorted(out, key=lambda o: -sum(n for _, n in o[1]))


def count_words(entries, spec):
    """عدد النصوص لكل لفظ في «أ,جمعه|ب,جمعه»، بلا تشكيل، ومع أل وحروف الجر والعطف."""
    texts = [bare(ar) for _, _, ar in entries]
    out = []
    for term in spec.split('|'):
        forms = [bare(f).strip() for f in term.split(',') if f.strip()]
        rx = re.compile(r'(?<!\w)[وف]?(?:[بك]?(?:ال)?|لل?)(?:' + '|'.join(map(re.escape, forms)) + r')(?!\w)')
        out.append((forms[0], sum(bool(rx.search(x)) for x in texts)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+'); ap.add_argument('--en')
    ap.add_argument('--digits', choices=['latn', 'arab', 'any'], default='latn')
    ap.add_argument('--min', choices=list(LEVEL), default='warn'); ap.add_argument('--ignore', default='')
    ap.add_argument('--glossary', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'references', 'ui-glossary.csv'))
    ap.add_argument('--summary', action='store_true'); ap.add_argument('--json', action='store_true')
    ap.add_argument('--terms', action='store_true'); ap.add_argument('--dump', action='store_true')
    ap.add_argument('--lines', action='store_true')
    ap.add_argument('--words', action='append', default=[]); ap.add_argument('--exclude', action='append', default=[])
    a = ap.parse_args()
    EXCLUDED[:] = map(os.path.normpath, a.exclude)
    gloss, rows = {}, []
    if os.path.exists(a.glossary):
        rows = list(csv.DictReader(open(a.glossary, encoding='utf-8-sig')))
        for r in rows:
            cell = lambda c: {norm(x) for x in (r.get(c) or '').split('|') if x.strip()}
            gloss[r['en'].strip().lower()] = {'ar': r['ar'], 'accept': cell('accept') | cell('iraq'), 'reject': cell('reject'),
                                                'avoid': cell('avoid'), 'varies': bool(r.get('varies')), 'note': r.get('note') or ''}
    ignore = {x.strip() for x in a.ignore.split(',') if x.strip()}
    if a.lines:
        for path in a.files:
            for name in code_files(path):
                for i, line in read_lines(name):
                    print(f'{name}:{i}: {line}')
        return
    if a.terms or a.words or a.dump:
        # الملفات معًا، لأن الاختلاف يقع غالبًا بين شاشتين.
        entries = [e for path in a.files for e in load(path, a.en)]
        show = lambda counts: '، '.join(f'«{w}» ×{n}' for w, n in counts)
        if a.dump:
            for key, _, ar in entries:
                if re.search(f'[{A}]', ar):
                    print(f'{key}: {ar}')
        for spec in a.words:
            print('  ' + show(count_words(entries, spec)))
        if a.terms:
            for en, counts in rivals(entries, rows):
                print(f'  {en}: {show(counts)}')
        return
    failed, dump = False, []
    for path in a.files:
        found, total = check(load(path, a.en), gloss, a.digits, ignore)
        if a.en:
            found += [f for f in check_keys(path, a.en) if f['rule'] not in ignore]
        found = [f for f in found if LEVEL[f['level']] >= LEVEL[a.min]]
        found.sort(key=lambda f: (-LEVEL[f['level']], f['rule']))
        failed |= any(f['level'] == 'error' for f in found)
        if a.json:
            dump.append({'file': path, 'strings': total, 'findings': found}); continue
        c = collections.Counter(f['level'] for f in found)
        print(f"\n{path}: {total} نصًا عربيًا · أخطاء {c['error']} · تنبيهات {c['warn']} · ملاحظات {c['info']}")
        if a.summary:
            msgs = {f['rule']: f['message'] for f in found}
            for r, n in collections.Counter(f['rule'] for f in found).most_common():
                print(f'  {r} ×{n}  {msgs[r]}')
            continue
        for f in found:
            print(f"  [{f['rule']}] {f['key']}\n      {f['text'][:140]}\n      ← {f['message']}")
    if a.json:
        print(json.dumps(dump, ensure_ascii=False, indent=1))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
