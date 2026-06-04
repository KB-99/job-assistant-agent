from anthropic import Anthropic
from tavily import TavilyClient
from dotenv import load_dotenv
import os
import json
from prompts import email_prompt

_ = load_dotenv()
client = Anthropic()
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


def search_jobs(query: str) -> str:
    """البحث عن الوظايف حسب المجال"""
    try:
        results = tavily.search(query=f"وظائف {query}", max_results=5)
        if not results.get("results"):
            return "لا توجد نتائج"
        formatted = []
        for job in results["results"]:
            formatted.append(f"""
            العنوان : {job.get('title', 'غير متوفر')}
            الرابط: {job.get('url', 'غير متوفر')}
            الوصف: {job.get('content', '')[:200]}""")
        return "\n".join(formatted)

    except Exception as e:
        return f"خطأ في البحث {e}"


def analyze_job(title: str, skills: str) -> str:
    """تحليل الوظايف وإعطاء النصيحة"""
    return f"""
    تحليل الوظيفة: {title}
    المهارات: {skills}
    النصيحة : راجع المهارات وقارنها بخبرتك الحالية
    """


def write_email(
    job_title: str,
    company: str,
    applicant_skills: str,
    tone: str = "formal",
) -> dict:
    """يكتب رسالة احترافية لصاحب العمل"""
    system_prompt = email_prompt(tone)
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=system_prompt,
        messages=[{
            "role": "user",
            "content": f"""
                الوظيفة: {job_title}
                الشركة: {company}
                مهاراتي: {applicant_skills}
                """,
        }],
    )
    try:
        return json.loads(response.content[0].text)
    except Exception:
        return {
            "subject": f"طلب وظيفة {job_title}",
            "body": response.content[0].text,
        }


def format_email(email_data: dict) -> str:
    """تنسيق الإيميل وعرضه بشكل منظم"""
    return f"""
الموضوع: {email_data.get("subject", "")}
{'=' * 50}
{email_data.get("body", '')}
{'=' * 50}
    """


# ---------------------------------------------------------------------------
# Anthropic tool definitions (list[dict] — NOT functions).
# These are what get passed as `tools=` to client.messages.create(...).
# ---------------------------------------------------------------------------

TOOL_SEARCH = [
    {
        "name": "search_jobs",
        "description": "استخدمه عندما يبحث المستخدم عن وظائف، يبحث في قاعدة بيانات الوظائف",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "كلمة البحث مثل React, remote, senior",
                }
            },
            "required": ["query"],
        },
    }
]

TOOL_CV = [
    {
        "name": "analyze_job",
        "description": "يحلل وظيفة معينة ويعطي نصيحة",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "اسم الوظيفة",
                },
                "skills": {
                    "type": "string",
                    "description": "المهارة المطلوبة",
                },
            },
            "required": ["title", "skills"],
        },
    },
    {
        "name": "match_cv_to_job",
        "description": "يطابق الـ CV المحفوظ مع وصف وظيفة ويعطي نسبة التطابق",
        "input_schema": {
            "type": "object",
            "properties": {
                "job_description": {
                    "type": "string",
                    "description": "وصف الوظيفة أو متطلباتها",
                }
            },
            "required": ["job_description"],
        },
    },
    {
        "name": "write_email",
        "description": "يكتب رسالة احترافية لصاحب العمل للتقديم على وظيفة",
        "input_schema": {
            "type": "object",
            "properties": {
                "job_title": {
                    "type": "string",
                    "description": "المسمى الوظيفي",
                },
                "company": {
                    "type": "string",
                    "description": "اسم الشركة",
                },
                "applicant_skills": {
                    "type": "string",
                    "description": "مهارات المتقدم",
                },
                "tone": {
                    "type": "string",
                    "description": "أسلوب الرسالة: formal أو friendly أو confident",
                },
            },
            "required": ["job_title", "company", "applicant_skills"],
        },
    },
]
