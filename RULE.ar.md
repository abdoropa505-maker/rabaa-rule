<div dir="rtl">

# قاعدة رباع لتنظيم الأكواد — القواعد الخمس بالتفصيل

الفكرة والمشروع لعبد الرحمن رباع. الإصدار 0.1، ديسمبر 2026.

[English](RULE.en.md) | العربية

الأمثلة مكتوبة بلغة بايثون. القواعد عن الوحدات والاعتماديات، فتنطبق على لغات أخرى بنفس الشكل.

---

## 1. تقسيم الدالة

**القاعدة.** الدالة التي تحمل أكثر من مسؤولية واحدة تُقسَّم حسب المسؤولية، لا حسب عدد الأسطر. المسؤوليات تُستخرج من المشروع نفسه: أقسام المساعدة، مجموعات الخيارات، الواجهة العامة.

**قبل**

```python
def build_report(rows, path, fmt):
    clean = [r for r in rows if r["amount"] is not None]
    by_month = {}
    for r in clean:
        by_month[r["month"]] = by_month.get(r["month"], 0) + r["amount"]
    if fmt == "csv":
        text = "month,total\n" + "\n".join(f"{m},{v}" for m, v in by_month.items())
    elif fmt == "md":
        text = "| month | total |\n|---|---|\n" + "\n".join(
            f"| {m} | {v} |" for m, v in by_month.items())
    else:
        text = "\n".join(f"{m}: {v}" for m, v in by_month.items())
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return sum(by_month.values())
```

**بعد**

```python
def _clean(rows):
    return [r for r in rows if r["amount"] is not None]

def _sum_by_month(rows):
    by_month = {}
    for r in rows:
        by_month[r["month"]] = by_month.get(r["month"], 0) + r["amount"]
    return by_month

def _as_csv(by_month):
    return "month,total\n" + "\n".join(f"{m},{v}" for m, v in by_month.items())

def _as_md(by_month):
    return "| month | total |\n|---|---|\n" + "\n".join(
        f"| {m} | {v} |" for m, v in by_month.items())

def _as_plain(by_month):
    return "\n".join(f"{m}: {v}" for m, v in by_month.items())

_FORMATS = {"csv": _as_csv, "md": _as_md}

def _write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def build_report(rows, path, fmt):
    by_month = _sum_by_month(_clean(rows))
    text = _FORMATS.get(fmt, _as_plain)(by_month)
    _write(path, text)
    return sum(by_month.values())
```

المسؤوليات الخمس صارت ظاهرة بالاسم: التنقية، التجميع، التنسيق، اختيار التنسيق، الكتابة.

**القياس في sqlmap.** دالة `cmdLineParser` في `lib/parse/cmdline.py` كانت دالة واحدة بـ1160 سطرًا. المسؤوليات قُرئت من `--help` الخاصة بالأداة: 16 مجموعة خيارات، ومعها الخيارات العامة والمخفية ومنسّق المساعدة ومعالجة argv، فأصبحت 20 دالة ودالة `_build_parser` تنادي عليها بالترتيب.

| المقياس | قبل | بعد |
|---|---|---|
| أسطر الدالة | 1160 | 32 |
| أطول دالة في الملف | 1160 | 214 |
| عدد الدوال في الملف | 8 | 29 |
| مجموع التعقيد | 118 | 139 |
| متوسط التعقيد للدالة | 14.75 | 4.79 |
| أقصى تعقيد | 101 | 86 |
| دوال فوق 100 سطر | 1 | 4 |
| أسطر الملف | 1257 | 1308 |

النقل كان حرفيًا: نفس العبارات، وأربع مسافات أقل في الإزاحة، ولم يتغير سطر منطق واحد. بقيت `--help` متطابقة بايت ببايت عدا شعار ASCII الذي يتغير في كل تشغيل، وأخرجت سبع حالات argv نفس الوسائط، ونجح `--smoke-test`، وبقي عدد نداءات `add_argument` 275.

**ملاحظة.** مجموع التعقيد زاد 21، وعدد الدوال الجديدة 21.

---

## 2. تقسيم الملف

**القاعدة.** الملف الذي يحمل أكثر من جزء متماسك يصبح أكثر من ملف. الكود ينتقل كما هو.

**قبل**

```
tqdm/std.py          1534 سطرًا: الاستثناءات، والتنسيق، وشريط التقدم نفسه
```

**بعد**

```
tqdm/_errors.py      الاستثناءات
tqdm/_format.py      تنسيق الأرقام والوقت
tqdm/std.py          شريط التقدم، ويستورد الملفين أعلاه
```

المستدعي لم يتغير: الأسماء العامة بقيت قابلة للاستيراد من نفس الموضع.

**القياس في tqdm**

| المقياس | قبل | بعد |
|---|---|---|
| أكبر ملف | 1534 | 1107 |
| أطول دالة | 200 | 181 |
| أقصى تعقيد | 52 | 40 |
| دوال فوق 100 سطر | 4 | 3 |
| دوال فوق 50 سطر | 14 | 16 |
| الاختبارات | 201 ناجحة | 201 ناجحة |

خرج `format_meter` كان متطابقًا حرفًا بحرف في ست حالات.

**القياس في python-diskcache.** كان `core.py` يحمل الثوابت وتنسيق الملف على القرص والكاش نفسه.

| المقياس | قبل | بعد |
|---|---|---|
| أكبر ملف | 2456 | 2151 |
| عدد الملفات | 7 | 9 |
| أسطر المشروع | 5407 | 5470 |
| الاختبارات | 249 ناجحة | 249 ناجحة |

تغيّر سطران في الاختبارات: `mock.patch("diskcache.core.open")` صار `mock.patch("diskcache.disk.open")` لأن `open` انتقل مع الكود. وكل الأسماء القديمة بقيت قابلة للاستيراد من `diskcache.core`.

---

## 3. تقليل الاعتماد المركزي

**القاعدة.** حين تستورد معظم الوحدات ملفًا واحدًا، تنتقل الأجزاء المشتركة إلى موضعها المناسب، وتستورد الوحدات من هناك.

**قبل**

```python
# in twelve modules
from core import SETTINGS, CacheError, Cache
```

**بعد**

```python
# const.py holds SETTINGS, errors.py holds CacheError, core.py holds Cache
from const import SETTINGS
from errors import CacheError
from core import Cache
```

ويعيد `core.py` تصدير الأسماء القديمة، فلا ينكسر شيء كان يستوردها.

**القياس في sqlmap.** كان `lib/core/common.py` مستوردًا من 85 وحدة.

| المقياس | قبل | بعد |
|---|---|---|
| وحدات تستورد `common.py` | 85 | 15 |
| أسطر `common.py` | 6111 | 4822 |
| حواف الاعتماديات في المشروع | 804 | 881 |

**القياس في python-diskcache.** كانت خمس وحدات من سبع تستورد `core.py`؛ بعد التقسيم صارت ثلاثًا.

---

## 4. تبسيط الشروط

**القاعدة.** نقل الفروع إلى دالة أخرى لا يحذفها. وحيث يسمح شكل الكود، تُكتب الفروع كبيانات: جدول أو خريطة توجيه بدل سلسلة شروط.

**قبل**

```python
def status_text(code):
    if code >= 500:
        return "server error"
    elif code >= 400:
        return "client error"
    elif code >= 300:
        return "redirect"
    return "ok"
```

**بعد**

```python
_BANDS = ((500, "server error"), (400, "client error"), (300, "redirect"))

def status_text(code):
    for floor, text in _BANDS:
        if code >= floor:
            return text
    return "ok"
```

ثلاث نقاط قرار صارت واحدة، وإضافة نطاق جديد صارت سطر بيانات.

**القياس في sqlmap.** بقيت معالجة argv بـ86 فرعًا بعد التقسيم. من 46 شرطًا في ذلك الجزء، أمكن تحويل 8 إلى قواعد. وعلى مستوى المشروع نزلت نقاط القرار من 110 إلى 102، وأقصى تعقيد في جزء argv من 86 إلى 26.

**القياس في python-diskcache.** كانت `check` بتعقيد 25، وقُسّمت إلى ثلاث دوال؛ فنزل أقصى تعقيد من 25 إلى 20، وبقيت نقاط القرار في المشروع 454.

---

## 5. الاستقلال

**القاعدة.** الوحدة لا تكشف تفاصيلها الداخلية، ولا تقرأ التفاصيل الداخلية لوحدة أخرى.

**قبل**

```python
from store import _index

def keys(store):
    return list(store._index)
```

**بعد**

```python
def keys(store):
    return store.keys()

# in store
def keys(self):
    return list(self._index)
```

**كيف يُقاس.** نسبة مفردات الوحدة (الأسماء والكلمات) التي لا تظهر خارج الوحدة. قِيست على مشاريع، وللمقارنة على نص مقسوم إلى 114 وحدة:

| المدونة | نسبة المفردات التي تبقى داخل الوحدة |
|---|---|
| django | 58.1% |
| sqlmap | 61.4% |
| نص من 114 وحدة | 62.2% |
| requests | 66.2% |
| tqdm | 70.6% |
| redis | 71.9% |

**القياس في python-diskcache.** التفاصيل في `const.py` و`disk.py`، ويعيد `core.py` تصديرها: كانت خمس وحدات تستورد الملف المركزي، وصارت ثلاثًا.

---

## ما لا تغطيه القاعدة

- لا تصلح الأخطاء البرمجية.
- لا تغيّر ما يفعله البرنامج.
- المشروع الصغير المسطح يعطي وحدات قليلة للقياس: requests فيه 17 وحدة، وقاس 0.85 على مقياس الجوار الذي تُرك لاحقًا.
- ليس كل شرط يمكن كتابته كبيانات: 8 من 46 في تجربة sqlmap.

أرقام كل ذلك في [EVIDENCE.ar.md](EVIDENCE.ar.md).

</div>
