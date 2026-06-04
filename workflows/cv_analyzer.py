from anthropic import Anthropic 
import json
from dotenv import load_dotenv
from prompts import extract_skills_from_cv_prompt,match_cv_to_job_prompt
_=load_dotenv()
client=Anthropic()


def extract_skills_from_cv(cv_text:str)->dict:
    response=client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system= extract_skills_from_cv_prompt,
        messages=[{"role":"user", "content":f"حلل هذا الcv:\n{cv_text}"}])

    try:
        return json.loads(response.content[0].text)
    except Exception:
        return {
            "skills":[],
            "years_experience":0,
            "current_title":"غير محدد",
            "summary":response.content[0].text
        }
    

def match_cv_to_job(cv_data:dict,job_description:str)->dict:
    response=client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=match_cv_to_job_prompt,
        messages=[{"role":"user","content":f"""بيانات المتقدم : {json.dumps(cv_data,ensure_ascii=False)} وصف الوظيفة:{job_description}"""}])
    

    try:
        return json.loads(response.content[0].text)
    except Exception:
        return{
            "match_percentage":0,
            "matching_skills":[],
            "missing_skills":[],
            "recommendation":response.content[0].text,
            "verdict":"unknown"
        }

def format_match_result(match:dict)->str:
    verdict_emoji = {
    "strong":  "🟢",
    "moderate": "🟡", 
    "weak":    "🔴",
    "unknown": "⚪"
}
    emoji=verdict_emoji.get(match.get("verdict","unknown"), "")
    return f"""
    {emoji}نسبة التطابق :{match.get("match_percentage",0)}%
    {','.join(match.get('matching_skills',[]))or "لا شيئ"}
    {','.join(match.get("missing_skills",[]))or"لاشيئ"}
    {match.get("recommendation","")}
    """
