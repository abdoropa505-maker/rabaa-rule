# The Rabaa Rule

**The Rabaa Rule — a five-part rule for organizing code. Idea and project by Abdelrahman Rabaa.**

English | [العربية](#النسخة-العربية)

Version 1.0 · December 2026 · Published for trial and evaluation

**The general principle.** Change the structure only when the result lowers the cost of understanding, changing, testing or extending it, without adding complexity or slowing it down. If you cannot measure the improvement, do not make the change.

## The five rules

**1. Split the function.**
A function that carries more than one responsibility is split by responsibility, not by line count. The list of responsibilities comes from the project itself (help sections, CLI option groups, public API), not from the person doing the split.

**2. Split the file.**
A file that holds more than one coherent part becomes more than one file. The code moves as it is: no line of logic changes during the move.

**3. Reduce central dependency.**
When most modules import one file, the parts they share move to where they belong, and the modules import from there instead.

**4. Simplify the conditions.**
Moving branches into another function does not remove them. Where the shape allows it, branches are rewritten as data: a table or a dispatch map instead of a chain of conditions.

**5. Keep units independent.**
A unit does not expose its internals, and does not read another unit's internals.

## How it is measured

Every change is measured before and after with the same script, on the same project:

- lines in the largest file, lines in the longest function
- cyclomatic complexity: maximum, mean, total; decision points
- number of functions and files
- dependency edges, and how many modules import one file
- test results, and a byte comparison of program output before and after

Before and after are reported together, including the numbers that got worse.

## The three experiments

| | sqlmap | tqdm | python-diskcache |
|---|---|---|---|
| Largest file (lines) | 1257 → 1308 | 1534 → 1107 | 2456 → 2151 |
| Longest function (lines) | 1160 → 32 | 200 → 181 | 172 → 131 |
| Max complexity | 101 → 86 after the split, 26 after simplifying the conditions | 52 → 40 | 25 → 20 |
| Total complexity | 118 → 139 | not measured | 688 → 694 |
| Decision points | 110 → 102 | not measured | 454 → 454 |
| Modules importing the central file | 85 → 15 | not measured | 5 → 3 |
| Tests | 123 cases, 0 differences | 201 → 201 | 249 → 249 |

Full tables, the verification steps and the numbers that got worse: [EVIDENCE.en.md](EVIDENCE.en.md).

## The tool — Rabaa RoleClass

`roleclass/` holds a single-file Python tool that classifies every function by the role it plays — `io`, `logic`, `validate`, `errors`, `cli_output`, `setup` — and points at the files that mix too many roles. On youtube-dl it classified 89.2% of production functions and left 10.8% unclassified. The tool is experimental: its limits are in `roleclass/README.md`, and the full run is in [EXPERIMENT-youtube-dl.en.md](EXPERIMENT-youtube-dl.en.md).

## When not to apply

Generated code, data modules, functional languages, a monolith moved without changing its boundaries, a single-file script, hot performance loops, tests and fixtures. The list, with the numbers behind it, is in [RULE.en.md](RULE.en.md#when-not-to-apply).

## Try it on your project

1. **Measure first.** Run the measurement on the code as it is and keep the output.
2. **Pick the largest unit**, a file or a function, and write down its responsibilities from the project itself.
3. **Move code literally.** No logic changes in the same step.
4. **Run the tests** and compare program output before and after.
5. **Simplify conditions as a separate step**, then measure again.
6. **Report before and after.** Keep what improved and revert what did not.

## What is in this repository

- `README.md` — this page: English first, Arabic below
- `RULE.en.md` / `RULE.ar.md` — each rule with a before/after example
- `EVIDENCE.en.md` / `EVIDENCE.ar.md` — the three experiments, the full tables, the verification, and what did not improve
- `REVIEWS.en.md` / `REVIEWS.ar.md` — the three outside reviews and what changed in v1.0
- `roleclass/` — the Rabaa RoleClass tool: `roleclass.py`, `README.md`, `README.ar.md`, `test_roleclass.py`, `TEST-RESULTS.md`, `example-report.md`
- `EXPERIMENT-youtube-dl.en.md` / `EXPERIMENT-youtube-dl.ar.md` — the tool run on youtube-dl
- `LICENSE` — CC BY 4.0

## License

© 2026 Abdelrahman Rabaa.

The documents in this repository are licensed under Creative Commons Attribution 4.0 International (CC BY 4.0): you can copy, share and adapt them, including commercially, as long as you credit the author, Abdelrahman Rabaa, and link to this repository.

Code samples in the documents are under the MIT license.

## Feedback

Open an issue on this repository with what you measured on your own project, before and after. Results that contradict the rule are as useful as results that support it.

---

## النسخة العربية

<div dir="rtl">

# قاعدة رباع لتنظيم الأكواد

**قاعدة رباع لتنظيم الأكواد — الفكرة والمشروع لعبد الرحمن رباع.**

الإصدار 1.0 · ديسمبر 2026 · منشورة للتجربة والتقييم

**المبدأ العام.** غيّر التركيب بس لما النتيجة تقلل تكلفة الفهم أو التعديل أو الاختبار أو التوسيع، من غير تعقيد أو بطء زيادة. لو مش قادر تقيس التحسن، متغيّرش.

## القواعد الخمس

**1. تقسيم الدالة.**
الدالة التي تحمل أكثر من مسؤولية واحدة تُقسَّم حسب المسؤولية، لا حسب عدد الأسطر. قائمة المسؤوليات تُستخرج من المشروع نفسه (أقسام المساعدة، مجموعات خيارات سطر الأوامر، الواجهة العامة)، لا من رأي من يقسّم.

**2. تقسيم الملف.**
الملف الذي يحمل أكثر من جزء متماسك يصبح أكثر من ملف. الكود ينتقل كما هو: لا يتغير سطر منطق واحد أثناء النقل.

**3. تقليل الاعتماد المركزي.**
حين تستورد معظم الوحدات ملفًا واحدًا، تنتقل الأجزاء المشتركة إلى موضعها المناسب، وتستورد الوحدات من هناك.

**4. تبسيط الشروط.**
نقل الفروع إلى دالة أخرى لا يحذفها. وحيث يسمح شكل الكود، تُكتب الفروع كبيانات: جدول أو خريطة توجيه بدل سلسلة شروط.

**5. الاستقلال.**
الوحدة لا تكشف تفاصيلها الداخلية، ولا تقرأ التفاصيل الداخلية لوحدة أخرى.

## كيف يُقاس

كل تغيير يُقاس قبل وبعد بنفس السكريبت وعلى نفس المشروع:

- أسطر أكبر ملف، وأسطر أطول دالة
- التعقيد السيكلوماتي: الأقصى والمتوسط والمجموع، ونقاط القرار
- عدد الدوال والملفات
- حواف الاعتماديات، وعدد الوحدات التي تستورد ملفًا واحدًا
- نتيجة الاختبارات، ومقارنة بايت ببايت لخرج البرنامج قبل وبعد

القبل والبعد يُعرضان معًا، بما في ذلك الأرقام التي ساءت.

## التجارب الثلاث

**sqlmap**
- أكبر ملف: من 1257 إلى 1308 سطر
- أطول دالة: من 1160 إلى 32 سطر
- أقصى تعقيد: من 101 إلى 86 بعد التقسيم، وإلى 26 بعد تبسيط الشروط
- مجموع التعقيد: من 118 إلى 139
- نقاط القرار: من 110 إلى 102
- الوحدات التي تستورد الملف المركزي: من 85 إلى 15
- الاختبارات: 123 حالة، صفر فروق

**tqdm**
- أكبر ملف: من 1534 إلى 1107 سطر
- أطول دالة: من 200 إلى 181 سطر
- أقصى تعقيد: من 52 إلى 40
- مجموع التعقيد: لم يُقس
- الاختبارات: 201 قبل و201 بعد

**python-diskcache**
- أكبر ملف: من 2456 إلى 2151 سطر
- أطول دالة: من 172 إلى 131 سطر
- أقصى تعقيد: من 25 إلى 20
- مجموع التعقيد: من 688 إلى 694
- نقاط القرار: 454 قبل و454 بعد
- الوحدات التي تستورد الملف المركزي: من 5 إلى 3
- الاختبارات: 249 قبل و249 بعد

الجداول الكاملة وخطوات التحقق والأرقام التي ساءت: [EVIDENCE.ar.md](EVIDENCE.ar.md).

## الأداة — رباع رول كلاس / Rabaa RoleClass

مجلد `roleclass/` فيه أداة بايثون من ملف واحد تصنّف كل دالة حسب دورها — `io` و`logic` و`validate` و`errors` و`cli_output` و`setup` — وتشير إلى الملفات التي تخلط أدوارًا كثيرة. على youtube-dl صنّفت 89.2% من دوال كود الإنتاج، و10.8% بقيت «مش عارف». الأداة تجريبية: قيودها في `roleclass/README.md`، والتجربة الكاملة في [EXPERIMENT-youtube-dl.ar.md](EXPERIMENT-youtube-dl.ar.md).

## امتى ما تطبقهاش

الكود المولَّد آليًا، ووحدات البيانات، واللغات الوظيفية، والمونوليث المنقول من غير تغيير حدوده، والملف الواحد، وحلقات الأداء الحرجة، والاختبارات والـfixtures. القائمة كاملة بأرقامها في [RULE.ar.md](RULE.ar.md).

## جرّبها على مشروعك

1. **قِس أولًا.** شغّل القياس على الكود كما هو، واحفظ الخرج.
2. **اختر أكبر وحدة**، ملفًا أو دالة، واكتب مسؤولياتها من المشروع نفسه.
3. **انقل الكود حرفيًا.** لا تغيير في المنطق في نفس الخطوة.
4. **شغّل الاختبارات**، وقارن خرج البرنامج قبل وبعد.
5. **بسّط الشروط في خطوة منفصلة**، ثم قِس مرة أخرى.
6. **اعرض القبل والبعد.** أبقِ ما تحسن، وارجع عمّا لم يتحسن.

## ما في هذا المستودع

- `README.md` — هذه الصفحة: الإنجليزي أولًا ثم العربي
- `RULE.ar.md` / `RULE.en.md` — كل قاعدة بمثال قبل وبعد
- `EVIDENCE.ar.md` / `EVIDENCE.en.md` — التجارب الثلاث، والجداول الكاملة، والتحقق، وما لم يتحسن
- `REVIEWS.ar.md` / `REVIEWS.en.md` — المراجعات التلاتة واللي اتغير في 1.0
- `roleclass/` — أداة رباع رول كلاس: `roleclass.py` و`README.md` و`README.ar.md` و`test_roleclass.py` و`TEST-RESULTS.md` و`example-report.md`
- `EXPERIMENT-youtube-dl.ar.md` / `EXPERIMENT-youtube-dl.en.md` — تجربة الأداة على youtube-dl
- `LICENSE` — رخصة المشاع الإبداعي نَسب المُصنَّف 4.0 دولي

## الرخصة

© 2026 عبد الرحمن رباع.

المستندات في هذا المستودع مرخَّصة برخصة المشاع الإبداعي نَسب المُصنَّف 4.0 دولي (CC BY 4.0): يمكنك نسخها ومشاركتها وتعديلها، بما في ذلك لأغراض تجارية، بشرط ذكر المؤلف، عبد الرحمن رباع، والإشارة إلى هذا المستودع.

أمثلة الكود داخل المستندات تحت رخصة MIT.

## الملاحظات

افتح Issue في هذا المستودع واكتب ما قِسته على مشروعك، قبل وبعد. النتائج التي تخالف القاعدة مفيدة بقدر النتائج التي تؤيدها.

</div>
