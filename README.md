# UniStack Language Guide / دليل لغة UniStack

**Language reference / مرجع اللغة**  
**Version / الإصدار:** `0.0.1-alpha`  
**Status / الحالة:** Alpha — syntax and behavior described here reflect the implementation in the supplied source archive.

---

## 1. About UniStack / نبذة عن UniStack

**English.** UniStack is a statically typed, brace-delimited programming language with English and Arabic spellings for many language keywords, types, and built-in functions. Its syntax includes functions, typed variables, control flow, arrays, structs, imports, and native function declarations. Install the VS Code extension and use the `unistack` terminal command to run source files.

**العربية.** UniStack لغة برمجية ذات أنواع محددة وأقواس معقوفة، وتوفر كلمات وأسماء عربية وإنجليزية لكثير من عناصرها. تشمل الصياغة الدوال والمتغيرات ذات الأنواع المحددة والتحكم في التدفق والمصفوفات والهياكل والاستيراد وتعريف الدوال الأصلية. ثبّت إضافة VS Code واستخدم الأمر `unistack` في الطرفية لتشغيل ملفات المصدر.

> UniStack resembles familiar compiled languages in several areas, but it is not Python and does not use Python syntax or runtime. Follow the grammar and examples in this guide.  
> تشبه UniStack بعض اللغات المترجمة المألوفة في جوانب عدة، لكنها ليست Python ولا تستخدم صياغتها أو بيئة تشغيلها. اتبع القواعد والأمثلة الواردة هنا.

## 2. Source files and command line / ملفات المصدر وسطر الأوامر

UniStack source files use `.us` or `.unistack`. To run a `.us` file from Visual Studio Code:

1. Install the UniStack extension in VS Code.
2. Open the folder containing your source file in VS Code.
3. Open the integrated terminal and run the command below, replacing `file.us` with your file's name.

```sh
unistack file.us
```

The `unistack` command runs the file through the UniStack command-line runner. Use the UniStack extension's documented setup to make this command available in the VS Code terminal.

يمكن أن تستخدم ملفات المصدر الامتداد `.us` أو `.unistack`. لتشغيل ملف `.us` من Visual Studio Code:

1. ثبّت إضافة UniStack في VS Code.
2. افتح المجلد الذي يحتوي على ملف المصدر في VS Code.
3. افتح الطرفية المدمجة واكتب الأمر التالي، مع استبدال `file.us` باسم ملفك:

```sh
unistack file.us
```

يشغّل الأمر `unistack` الملف باستخدام مشغّل UniStack. اتبع إعداد إضافة UniStack لتوفير هذا الأمر في طرفية VS Code.

## 3. First program and entry point / البرنامج الأول ونقطة البدء

```unistack
دالة رئيسية() -> عدد {
    اطبع("مرحبًا من UniStack");
    ارجع 0;
}
```

```unistack
def main() -> int {
    print("Hello from UniStack");
    return 0;
}
```

The entry function can be named `main` or `رئيسية`. It takes no parameters in the command-line runner and must return an integer (`int` or `عدد`) when used as the entry point. If a source file has executable top-level statements, the runner places them before the entry function body, or creates a `main` function when no entry function exists.

يمكن تسمية دالة البدء `main` أو `رئيسية`. لا تستقبل معاملات في مشغّل سطر الأوامر، ويجب أن تعيد عددًا صحيحًا (`int` أو `عدد`) عند استخدامها كنقطة بدء. إذا احتوى الملف على تعليمات تنفيذية خارج الدوال، يضعها المشغّل قبل محتوى دالة البدء، أو ينشئ دالة `main` عند عدم وجود دالة بدء.

## 4. Lexical rules / قواعد كتابة الرموز

- Identifiers may contain Unicode letters, digits, and underscores, and must begin with a letter or underscore. Arabic identifiers are accepted. Names remain case-sensitive.  
  يمكن أن تحتوي الأسماء على حروف Unicode وأرقام وشرطة سفلية، ويجب أن تبدأ بحرف أو شرطة سفلية. تُقبل الأسماء العربية، وتظل الأسماء حساسة لحالة الأحرف.
- Integer and decimal literals use ASCII digits. A decimal point distinguishes a floating-point literal, for example `3.14`.  
  تُكتب الأعداد بالأرقام اللاتينية؛ وتدل النقطة على العدد العشري، مثل `3.14`.
- Strings are enclosed in double quotes.  
  تُحاط النصوص بعلامتي اقتباس مزدوجتين.
- A line comment starts with `//` and continues to the end of the line.  
  يبدأ التعليق السطري بـ `//` ويستمر حتى نهاية السطر.
- Blocks use `{` and `}`. Most declarations and simple statements end with `;`.  
  تُكتب الكتل بين `{` و`}`. وتنتهي معظم التعريفات والتعليمات البسيطة بـ `;`.
- The lexer does not implement string escape processing. Keep a string literal on one line and do not rely on backslash escapes.  
  لا يعالج المحلل تسلسلات الهروب داخل النصوص. اكتب النص في سطر واحد، ولا تعتمد على صيغ الشرطة المائلة العكسية.

## 5. Variables and types / المتغيرات والأنواع

Variables are declared with `local` and an explicit type. Arabic alternatives are `متغير` and `محلي`.

تُعرّف المتغيرات باستخدام `local` مع تحديد النوع صراحةً. ومن بدائلها العربية `متغير` و`محلي`.

```unistack
local count: int = 3;
local title: str = "UniStack";
متغير عدد_العناصر: عدد = 3;
محلي العنوان: نص = "UniStack";
```

A declared variable can be reassigned. The value must be compatible with its declared type.

يمكن إسناد قيمة جديدة إلى المتغير بعد تعريفه، ويجب أن تتوافق القيمة مع نوعه.

```unistack
count = count + 1;
count += 1;
```

### Built-in type names / أسماء الأنواع المدمجة

| English type | Arabic spelling(s) | Meaning |
|---|---|---|
| `int`, `i8`, `i32`, `i64` | `عدد`, `عدد8`, `عدد32`, `عدد64` | Integer types; `int` is the compiler's default integer type. / أنواع صحيحة؛ `int` هو النوع الافتراضي للأعداد الصحيحة. |
| `float`, `f32`, `f64` | `عشري`, `عشري32`, `عشري64` | Floating-point types. / أنواع الأعداد العشرية. |
| `str`, `string`, `cstring` | `نص`, `سلسلة`, `مؤشر_نصي` | Text or C-compatible character pointer types. / أنواع النصوص أو مؤشرات المحارف المتوافقة مع C. |
| `bool` | `منطقي` | Boolean type. / النوع المنطقي. |
| `void` | `فارغ` | No return value. / دون قيمة إرجاع. |
| `list`, `array` | `قائمة`, `مصفوفة` | Dynamic list type. / نوع قائمة ديناميكية. |
| `map`, `table` | `خريطة`, `جدول` | Map type. / نوع خريطة. |
| `object` | `كائن` | Object type. / نوع كائن. |
| `pointer` | `مؤشر` | Pointer type. / نوع مؤشر. |
| `value` | `قيمة` | Dynamic boxed value. / قيمة ديناميكية مغلّفة. |
| `result`, `Result` | `نتيجة` | Result value type. / نوع قيمة النتيجة. |
| `callback`, `function` | `دالة_استدعاء` | Function-pointer type. / نوع مؤشر إلى دالة. |
| `number`, `boolean`, `file` | `رقم`, `منطقي`, `ملف` | Additional names recognized by the type parser; supported operations depend on compiler mappings. / أسماء إضافية يتعرف إليها محلل الأنواع؛ وتعتمد العمليات المدعومة على تعيينات المترجم. |

The source also lists `pointer`, `value`, `map`, `object`, `callback`, `result`, `number`, `string`, `boolean`, `table`, `file`, and `FILE`. Recognition as a type name does not guarantee that every operation or alias behaves identically. Generic-looking forms such as `Result<int>` are parsed; the compiler maps `Result<T>` to its dynamic result representation.

يضم المصدر كذلك الأسماء `pointer` و`value` و`map` و`object` و`callback` و`result` و`number` و`string` و`boolean` و`table` و`file` و`FILE`. التعرف إلى الاسم بوصفه نوعًا لا يعني أن كل العمليات أو البدائل تعمل بالطريقة نفسها. يقبل المحلل صيغًا مثل `Result<int>`، ويحوّلها المترجم إلى تمثيل النتيجة الديناميكي.

## 6. Functions / الدوال

A function declaration uses `def`, a name, typed parameters, `->`, a return type, and a block. Arabic `دالة` is an equivalent keyword. Parameters are written as `name: type`.

يتكون تعريف الدالة من `def` ثم الاسم والمعاملات المحددة الأنواع ثم `->` ونوع الإرجاع وكتلة التعليمات. والكلمة العربية `دالة` بديل مكافئ. يُكتب كل معامل بصيغة `الاسم: النوع`.

```unistack
def add(left: int, right: int) -> int {
    return left + right;
}

دالة اجمع(الأول: عدد, الثاني: عدد) -> عدد {
    ارجع الأول + الثاني;
}
```

`return` and `ارجع` return a value. The parser requires a semicolon after a returned expression. A non-void function must return a value on every path, as checked by the compiler.

تعيد `return` و`ارجع` قيمة. ويتطلب المحلل فاصلة منقوطة بعد تعبير الإرجاع. يجب أن تعيد الدالة غير الفارغة قيمة في كل المسارات، ويتحقق المترجم من ذلك.

Use `export def` or `صدّر دالة` to mark a function as exported from an imported module.

استخدم `export def` أو `صدّر دالة` لوضع علامة التصدير على دالة من وحدة مستوردة.

## 7. Operators and expressions / المعاملات والتعبيرات

| Purpose / الاستخدام | Operators / المعاملات |
|---|---|
| Arithmetic / الحساب | `+`, `-`, `*`, `/`, `%` |
| Comparison / المقارنة | `==`, `!=`, `<`, `<=`, `>`, `>=` |
| Logical / المنطق | `&&`, `||`, `!` |
| Assignment / الإسناد | `=`, `+=`, `-=`, `*=`, `/=` |
| Increment and decrement / الزيادة والنقصان | `++`, `--` (postfix form, for example `i++`) |
| Grouping and access / التجميع والوصول | `( )`, `[ ]`, `.`, function calls `name(...)` |

Arithmetic supports integer and floating-point values of matching types. `+` also concatenates strings. The parser recognizes `^`, but the compiler does not implement it for ordinary integer or floating-point operands; do not use it as exponentiation. Logical operators are implemented as low-level boolean operations, not documented short-circuit operators.

تدعم العمليات الحسابية الأعداد الصحيحة والعشرية المتوافقة في النوع. كما يدمج `+` النصوص. يتعرف المحلل إلى `^`، لكن المترجم لا ينفذه للأعداد الصحيحة أو العشرية العادية؛ لذلك لا تستخدمه للأس. وتُنفذ المعاملات المنطقية كعمليات منطقية منخفضة المستوى، وليست موثقة على أنها قصيرة الدارة.

## 8. Branches and loops / التفرع والحلقات

Conditions and loop bodies use braces. English and Arabic keyword spellings are listed below.

تُكتب الشروط وأجسام الحلقات بين الأقواس المعقوفة. يوضح الجدول التالي الكلمات الإنجليزية والعربية.

```unistack
if count > 0 {
    print("positive");
} else {
    print("zero or negative");
}

اذا count > 0 {
    اطبع("موجب");
} وإلا {
    اطبع("صفر أو سالب");
}
```

`elif` and `وإلا_إذا` introduce another condition. `else if` is also parsed. A `while` loop repeats while its condition is true. `break` (`اكسر`, `توقف`) exits a loop, and `continue` (`استمر`) advances to its next iteration.

تبدأ `elif` و`وإلا_إذا` شرطًا إضافيًا. كما يقبل المحلل `else if`. تكرر `while` التعليمات ما دام شرطها صحيحًا. تنهي `break` (`اكسر` أو `توقف`) الحلقة، وتنقل `continue` (`استمر`) التنفيذ إلى التكرار التالي.

A C-style `for` loop has a typed initialization, condition, and action. A `for ... in` loop iterates over a dynamic list or map; map iteration yields keys.

تتكون حلقة `for` ذات النمط C من تهيئة محددة النوع وشرط وتعليمة تحديث. وتكرر `for ... in` على قائمة ديناميكية أو خريطة؛ ويكون العنصر الناتج عند المرور على الخريطة مفتاحًا.

```unistack
for (local i: int = 0; i < 5; i++) {
    print("item");
}

for key in items {
    print("key");
}
```

## 9. Arrays, lists, and indexing / المصفوفات والقوائم والفهرسة

Square brackets create an array literal and access an element by index. The compiler represents a literal array as a fixed-size array. The dynamic list API is separate and uses runtime functions.

تنشئ الأقواس المربعة مصفوفة حرفية، وتُستخدم أيضًا للوصول إلى عنصر بالفهرس. يمثّل المترجم المصفوفة الحرفية كمصفوفة ثابتة الحجم. أما واجهة القائمة الديناميكية فتستخدم دوال بيئة التشغيل.

```unistack
local fixed: int = [10, 20, 30][0];
```

Dynamic-list built-ins include `list_new()`, `push(list, value)`, `pop(list)`, `get(list, index)`, `set(list, index, value)`, and `list_length(list)`. `len(list)` also accepts a dynamic list. Values placed in dynamic containers use the runtime's dynamic value representation.

تشمل دوال القائمة الديناميكية `list_new()` و`push(list, value)` و`pop(list)` و`get(list, index)` و`set(list, index, value)` و`list_length(list)`. تقبل `len(list)` قائمة ديناميكية أيضًا. تخزّن الحاويات الديناميكية القيم بتمثيل بيئة التشغيل للقيم الديناميكية.

## 10. Structs and member access / الهياكل والوصول إلى الحقول

Declare a struct with `type Name struct` and define its fields inside braces. A field declaration ends with a semicolon. Struct values use `Name { field: value }` syntax; fields can be read or assigned with dot notation.

عرّف الهيكل بصيغة `type Name struct`، واكتب حقوله بين الأقواس المعقوفة. ينتهي تعريف الحقل بفاصلة منقوطة. تُنشأ قيمة الهيكل بالصيغة `Name { field: value }`، ويُقرأ الحقل أو يُعدّل باستخدام النقطة.

```unistack
type Point struct {
    x: int;
    y: int;
}

local origin: Point = Point { x: 0, y: 0 };
origin.x = 5;
```

The parser also recognizes `هيكل` as the Arabic form of `struct`; field names and custom type names are identifiers.

يتعرف المحلل كذلك إلى `هيكل` بديلًا عربيًا لـ `struct`. أسماء الحقول والأنواع المعرفة من المستخدم تُكتب كأسماء عادية.

## 11. Strings and built-in functions / النصوص والدوال المدمجة

The following built-ins have Arabic aliases in the source. Call aliases with the same arguments as their English names.

للدوال المدمجة التالية بدائل عربية في المصدر. استخدم البديل العربي مع المعاملات نفسها للاسم الإنجليزي.

| English name | Arabic alias | Purpose / الغرض |
|---|---|---|
| `print` | `اطبع`, `أطبع` | Print text; supports C-style formatting when additional arguments are supplied. / طباعة النص؛ وتدعم تنسيق C عند تمرير معاملات إضافية. |
| `system` | `نظام` | Call the C `system` function. / استدعاء دالة C المسماة `system`. |
| `sprint` | `نسق` | Call C `sprintf`. / استدعاء `sprintf` من C. |
| `concat(a, b)` | `دمج(a, b)` | Concatenate two strings. / دمج نصين. |
| `len(text)` / `utf8_length(text)` | `طول(text)` / `طول_النص(text)` | Get UTF-8 character count for text; `len` also accepts a dynamic list. / حساب عدد محارف UTF-8؛ وتقبل `len` قائمة ديناميكية أيضًا. |
| `slice(text, start, length)` | `قص(text, start, length)` | Return a UTF-8 slice by character offset and length. / إرجاع مقطع UTF-8 حسب موضع المحرف وطول المقطع. |
| `find(text, pattern)` | `ابحث(text, pattern)` | Find a substring; returns its byte offset or `-1`. / البحث عن مقطع؛ يعيد موضع البايت أو `-1`. |
| `char_at(text, index)` | `حرف_عند(text, index)` | Return a character's code point. / إرجاع رقم المحرف عند الفهرس. |
| `byte_at(text, index)` | `بايت_عند(text, index)` | Return the byte at an offset. / إرجاع البايت عند الموضع. |
| `read_file(path)` | `اقرأ_ملف(path)` | Read a UTF-8 text file. / قراءة ملف نصي بترميز UTF-8. |
| `to_string(value)` | `حول_لنص(value)` | Convert a supported value to text. / تحويل قيمة مدعومة إلى نص. |
| `type_of(value)` | `نوع_القيمة(value)` | Return the runtime type name. / إرجاع اسم نوع القيمة أثناء التشغيل. |
| `min(a, b)`, `max(a, b)`, `abs(x)` | `أصغر`, `أكبر`, `مطلق` | Numeric helpers. / دوال مساعدة للأعداد. |
| `round(x)`, `floor(x)`, `ceil(x)` | `قرب`, `أرضية`, `سقف` | Floating-point rounding helpers. / دوال تقريب للأعداد العشرية. |

**Example / مثال:**

```unistack
local greeting: str = "Hello" + " UniStack";
local characters: int = len(greeting);
local position: int = find(greeting, "UniStack");
print(greeting);
```

## 12. Maps, objects, and results / الخرائط والكائنات والنتائج

Maps use string keys. The runtime API provides `map_new()`, `map_set(map, key, value)`, `map_get(map, key)`, and `map_has(map, key)`. The Arabic aliases are `خريطة_جديدة`, `ضع_قيمة`, `اجلب_قيمة`, and `تحتوي`.

تستخدم الخرائط مفاتيح نصية. توفر بيئة التشغيل `map_new()` و`map_set(map, key, value)` و`map_get(map, key)` و`map_has(map, key)`. وبدائلها العربية `خريطة_جديدة` و`ضع_قيمة` و`اجلب_قيمة` و`تحتوي`.

Objects use `object_new()`, `object_set(object, field, value)`, and `object_get(object, field)`. The runtime also exposes parent/child relations through `object_set_parent` and `object_add_child`. Arabic aliases include `كائن_جديد`, `ضع_خاصية`, `اجلب_خاصية`, `اربط_أب`, and `اربط_ابن`.

تستخدم الكائنات `object_new()` و`object_set(object, field, value)` و`object_get(object, field)`. وتوفر بيئة التشغيل كذلك علاقات الأب والابن عبر `object_set_parent` و`object_add_child`. تشمل البدائل العربية `كائن_جديد` و`ضع_خاصية` و`اجلب_خاصية` و`اربط_أب` و`اربط_ابن`.

The result API includes `result_ok(value)`, `result_err(value)`, `is_ok(result)`, and `unwrap(result)`, with Arabic aliases `نجاح`, `فشل`, `هل_نجح`, and `استخرج`. JSON support is exposed as `json_encode(value)` and `json_decode(text)` with aliases `ترميز_جيسون` and `فك_ترميز_جيسون`.

تتضمن واجهة النتائج `result_ok(value)` و`result_err(value)` و`is_ok(result)` و`unwrap(result)`، وبدائلها العربية `نجاح` و`فشل` و`هل_نجح` و`استخرج`. وتتوفر معالجة JSON عبر `json_encode(value)` و`json_decode(text),` وبديليهما `ترميز_جيسون` و`فك_ترميز_جيسون`.

## 13. Errors and try/catch / الأخطاء ومعالجتها

`try expression catch name { ... }` evaluates an expression, then runs the catch block if the runtime reports an error. `حاول` and `التقط` are the Arabic keywords. The catch variable contains the error message as a string.

تقيّم `try expression catch name { ... }` تعبيرًا، ثم تنفذ كتلة المعالجة إذا أبلغت بيئة التشغيل عن خطأ. والكلمتان العربيتان هما `حاول` و`التقط`. يحتوي متغير المعالجة على رسالة الخطأ كنص.

```unistack
try json_decode("not json") catch error {
    print(error);
}
```

## 14. Imports and native functions / الاستيراد والدوال الأصلية

Import a source module by name or path using `import "module";`. The Arabic keyword is `استورد`. Module code is loaded from the configured library location; file imports can use `.us` or `.unistack`. Module functions are called with `module.function(...)`. Functions declared with `export` are the module's public functions.

استورد وحدة باسم أو مسار باستخدام `import "module";`، والكلمة العربية هي `استورد`. يُحمّل كود الوحدة من مسار المكتبات المحدد؛ ويمكن أن تستخدم ملفاتها `.us` أو `.unistack`. تُستدعى دوال الوحدة بالصيغة `module.function(...)`. وتُعد الدوال المسبوقة بـ `export` دوال عامة في الوحدة.

Native function declarations have this form:

تُكتب تصريحات الدوال الأصلية بهذه الصيغة:

```unistack
extern "library-name" def native_name(arg: int) -> int;
```

The declaration links a native library and describes the function signature. `extern` has the Arabic alias `خارجي`. Native library paths and ABI types must match the actual library.

يربط التصريح مكتبة أصلية ويحدد توقيع الدالة. والبديل العربي لـ `extern` هو `خارجي`. يجب أن تتطابق مسارات المكتبة الأصلية وأنواع ABI مع المكتبة الفعلية.

## 15. Keyword reference / مرجع الكلمات المحجوزة

| English | Arabic forms accepted / البدائل العربية المقبولة |
|---|---|
| `local` | `متغير`, `محلي` |
| `def` | `دالة` |
| `export` | `صدّر`, `صدر` |
| `return` | `ارجع`, `أرجع` |
| `if` | `اذا`, `إذا` |
| `elif` | `وإلا_إذا` |
| `else` | `وإلا` |
| `true` | `صحيح` |
| `false` | `خطأ` |
| `null`, `nullptr` | `لاشيء`, `لا_شيء` |
| `while` | `طالما` |
| `continue` | `استمر` |
| `break` | `اكسر`, `توقف` |
| `for` | `لكل` |
| `in` | `في` |
| `try` | `حاول` |
| `catch` | `التقط` |
| `import` | `استورد` |
| `extern` | `خارجي` |
| `len` | `طول` |
| `type` | `نوع` |
| `struct` | `هيكل` |

The punctuation and operators remain the same in both language styles. Arabic keywords do not translate identifiers, string contents, punctuation, or the structural type names used in declarations.

تبقى علامات الترقيم والمعاملات كما هي في الصيغتين. لا تترجم الكلمات العربية أسماء المتغيرات أو محتوى النصوص أو علامات الترقيم أو أسماء الأنواع البنيوية المستخدمة في التعريفات.

## 16. Current implementation boundaries / حدود التنفيذ الحالي

- This release identifies itself as `unistackLang v0.0.1-alpha`. Grammar and runtime behavior may change as the project develops.  
  يعرّف هذا الإصدار نفسه باسم `unistackLang v0.0.1-alpha`. قد تتغير القواعد وسلوك بيئة التشغيل مع تطور المشروع.
- The documented user workflow in this guide is to install the VS Code extension and run a `.us` source file with `unistack file.us`.  
  طريقة الاستخدام الموثقة في هذا الدليل هي تثبيت إضافة VS Code وتشغيل ملف المصدر `.us` بالأمر `unistack file.us`.
- There is no indentation-based block syntax. Use braces.  
  لا تستخدم المسافات البادئة لتحديد الكتل؛ استخدم الأقواس المعقوفة.
- Static array literals and dynamic lists are separate mechanisms. Use the documented list built-ins for dynamic lists.  
  المصفوفات الحرفية الثابتة والقوائم الديناميكية آليتان منفصلتان. استخدم دوال القوائم الموثقة للقوائم الديناميكية.
- Type names listed by the lexer may be more numerous than types with fully implemented operations.  
  قد تكون أسماء الأنواع التي يتعرف إليها المحلل أكثر من الأنواع التي تتوفر لها جميع العمليات.
- The project archive includes source modules but no standalone language specification, dependency manifest, or user library examples. This guide records the syntax and behavior found in those modules.  
  يحتوي أرشيف المشروع على وحدات المصدر، لكنه لا يتضمن مواصفة مستقلة للغة أو ملف اعتماديات أو أمثلة لمكتبات المستخدم. يوثق هذا الدليل الصياغة والسلوك الواردين في تلك الوحدات.

---

**End of reference / نهاية المرجع**
