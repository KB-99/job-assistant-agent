# 💼 Job Search Multi-Agent System

نظام بحث عن الوظائف متعدد الوكلاء (Multi-Agent) مبني باستخدام **Python + LangGraph + Anthropic Claude API** مباشرةً (بدون نماذج LangChain). يساعدك على البحث عن الوظائف، تحليل سيرتك الذاتية ومطابقتها مع الوظائف، وكتابة رسائل التقديم الاحترافية — مع خطوة موافقة بشرية (Human-in-the-Loop) قبل إرسال أي إيميل.

---

## ✨ المميزات

- 🤖 **Orchestrator ذكي** يوجّه الطلب إلى الوكيل المناسب (بحث / سيرة ذاتية / رد مباشر).
- 🔎 **البحث عن الوظائف** عبر Tavily Search API.
- 📄 **تحليل السيرة الذاتية** (PDF) واستخراج المهارات وسنوات الخبرة تلقائيًا.
- 🎯 **مطابقة السيرة الذاتية مع الوظيفة** مع نسبة تطابق ونصائح.
- ✉️ **كتابة رسائل التقديم** بأساليب متعددة (formal / friendly / confident).
- 🧠 **حلقة المراجعة الذاتية (Reflection)** تنقد الإيميل وتعيد كتابته إذا كان التقييم منخفضًا.
- 🙋 **موافقة بشرية (Human-in-the-Loop)** عبر `interrupt` قبل إرسال أي إيميل.
- 💾 **ذاكرة محادثة** عبر `MemorySaver` من LangGraph.
- 🖥️ **واجهتان:** سطر أوامر (`main.py`) وواجهة Streamlit تفاعلية (`app.py`).

---

## 🏗️ مخطط المشروع (Architecture)

```
                         ┌──────────────────┐
        user input ─────▶│   orchestrator   │  (يقرر أي وكيل يعمل)
                         └────────┬─────────┘
              ┌───────────────────┼───────────────────┐
              ▼                   ▼                   ▼
      ┌──────────────┐    ┌──────────────┐     ┌──────────┐
      │ search_agent │    │   cv_agent   │     │  direct  │
      │ (search_jobs)│    │ analyze_job  │     │ رد مباشر │
      └──────┬───────┘    │ match_cv     │     └────┬─────┘
             │            │ write_email  │          │
             │            └──────┬───────┘          │
             └─────────┬─────────┘                  │
                       ▼                            │
                 ┌───────────┐                      │
                 │  execute  │  (ينفّذ الأداة + interrupt للإيميل)
                 └─────┬─────┘                      │
                       ▼                            │
                 ┌───────────┐                      │
                 │  reflect  │  (تقييم الإيميل 1–10) │
                 └─────┬─────┘                      │
                       ▼                            │
                 ┌───────────┐                      │
                 │  revise   │  (إعادة الكتابة عند الحاجة)
                 └─────┬─────┘                      │
                       ▼                            ▼
                 ┌───────────┐                  ┌───────┐
                 │  answer   │ ───────────────▶ │  END  │
                 └───────────┘                  └───────┘
```

### بنية الملفات

```
do/
├── workflows/
│   ├── tools.py         # الأدوات + تعريفات TOOL_SEARCH / TOOL_CV (list[dict] بصيغة Anthropic)
│   ├── prompts.py       # جميع الـ system prompts
│   ├── cv_analyzer.py   # استخراج المهارات + مطابقة السيرة الذاتية
│   ├── agent.py         # الـ nodes + بناء الـ graph (LangGraph)
│   ├── main.py          # تشغيل عبر سطر الأوامر
│   └── app.py           # واجهة Streamlit
├── requirements.txt
├── .gitignore
└── README.md
```

---

## ⚙️ التثبيت

```bash
# 1) أنشئ بيئة افتراضية
python3 -m venv .venv
source .venv/bin/activate        # على Windows: .venv\Scripts\activate

# 2) ثبّت المكتبات
pip install -r requirements.txt
```

أنشئ ملف `.env` في جذر المشروع وضع فيه مفاتيح الـ API:

```env
ANTHROPIC_API_KEY=your_anthropic_key
TAVILY_API_KEY=your_tavily_key
```

> 🔐 ملف `.env` متجاهَل في `.gitignore` — لا تضع المفاتيح في أي مكان آخر.

---

## 🚀 الاستخدام

شغّل الأوامر من داخل مجلد `workflows/`:

```bash
cd workflows
```

**واجهة سطر الأوامر:**

```bash
python main.py
```

**واجهة Streamlit (موصى بها):**

```bash
streamlit run app.py
```

في واجهة Streamlit يمكنك:
- 📄 رفع سيرتك الذاتية (PDF) من الشريط الجانبي وتحليلها.
- 💬 المحادثة للبحث عن الوظائف أو طلب مطابقة السيرة الذاتية.
- ✉️ مراجعة الإيميل المقترح ونسخه، والموافقة/الرفض على إرساله عبر الأزرار.

---

## 🧩 التقنيات

- [Anthropic Claude](https://www.anthropic.com/) — النماذج اللغوية (Claude Haiku 4.5).
- [LangGraph](https://github.com/langchain-ai/langgraph) — تنسيق الوكلاء + الذاكرة + Human-in-the-Loop.
- [Tavily](https://tavily.com/) — البحث عن الوظائف.
- [Streamlit](https://streamlit.io/) — الواجهة التفاعلية.
- [pypdf](https://pypi.org/project/pypdf/) — قراءة ملفات الـ PDF.
