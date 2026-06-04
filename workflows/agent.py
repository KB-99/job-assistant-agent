from langgraph.graph import StateGraph,END
from anthropic import Anthropic
from cv_analyzer import extract_skills_from_cv, format_match_result, match_cv_to_job
from tools import TOOL_SEARCH, TOOL_CV, search_jobs, write_email, format_email, analyze_job
from prompts import orchestrator_prompt,search_prompt,cv_prompt,answer_prompt,direct_prompt,reflection_prompt ,revision_prompt
from dotenv import load_dotenv 
from typing import TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt
from langgraph.errors import GraphBubbleUp
import re
_ =load_dotenv()
client= Anthropic()



class AgentState(TypedDict):
    messages:list[dict]
    tool_result:str
    final_answer:str
    cv_data:dict
    current_agent:str
    last_email:dict
    email_score:int
    email_critique:str
    needs_revision:bool
    revision_count:int
    

def orchestrator_node(state:AgentState)->AgentState:
    print("يقرر...")

    response=client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        system=orchestrator_prompt,
        messages=state["messages"]
    )
    for block in response.content:
        if hasattr(block,"text"):
            decision=block.text.strip().lower() 
            break
    
    if "search" in decision:
        state["current_agent"]="search_agent"
    elif"cv"in decision:
        state["current_agent"]="cv_agent"
    else:
        state["current_agent"]="direct"

    print(f"قرر: {state['current_agent']}")
    return state





def search_agent_node(state:AgentState)->AgentState:
    print("search agent يعمل")
    
    response=client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=search_prompt,
        tools= TOOL_SEARCH,
        messages=state["messages"]
    )
    if response.stop_reason=="tool_use":
        tool_block=next (b for b in response.content if b.type=="tool_use")
        state["messages"].append({"role":"assistant","content":f'[استخدم أداة :{tool_block.name}]'})
        query=tool_block.input["query"]
        state["tool_result"]=f"search_jobs|{query}|{tool_block.id}"
    else:
        state["final_answer"]=response.content[0].text
        state["tool_result"]="none"
    return state


def cv_agent_node(state:AgentState)->AgentState:
    print("cv agent يعمل ....")

    system_prompt=cv_prompt(state.get("cv_data"))
    response=client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=system_prompt,
        tools=TOOL_CV,
        messages=state["messages"])
    
    if response.stop_reason=="tool_use":
        tool_block=next (b for b in response.content if b.type=="tool_use")
        state["messages"].append({"role":"assistant","content":f'[استخدم أداة :{tool_block.name}]'})

        if tool_block.name=="analyze_job":
            title=tool_block.input.get("title","")
            skills=tool_block.input.get("skills","")
            state["tool_result"]=f"analyze_job|{title}~{skills}|{tool_block.id}"

        elif tool_block.name=="match_cv_to_job":
            job_desc=tool_block.input.get("job_description","")
            state["tool_result"]=f"match_cv_to_job|{job_desc}|{tool_block.id}"

        elif tool_block.name=="write_email":
            job_title= tool_block.input.get("job_title","")
            company=tool_block.input.get("company","")
            skills=tool_block.input.get("applicant_skills","")
            tone=tool_block.input.get("tone","formal")
            state["tool_result"]=f"write_email|{job_title}~{company}~{skills}~{tone}|{tool_block.id}"
    else:  
        for block in response.content:
            if hasattr(block,"text"):
                state["final_answer"]=block.text
                break
        state["tool_result"]="none"
    return state
    



def execute_node(state:AgentState)->AgentState:
    print("تنفيذ الأداة...")
    try:

        parts=state["tool_result"].split("|",2)
        tool_name = parts[0]
        tool_input = parts[1]
        tool_use_id =parts[2]   
        
        if tool_name == "search_jobs":
            result_text=search_jobs(tool_input)
            if not result_text:
                result_text="لا توجد نتايج"
        
        elif tool_name=="analyze_job":
            parts_job=tool_input.split("~")
            title=parts_job[0]if len(parts_job)>0 else ""
            skills=parts_job[1] if len(parts_job)>1 else""
            result_text= analyze_job(title,skills)



        elif tool_name=="match_cv_to_job":
            if not state.get("cv_data"):
                result_text="يرجى رفع/تحليل الـ CV أولاً قبل المطابقة"
            else:
                match=match_cv_to_job(state["cv_data"],tool_input)
                result_text=format_match_result(match)


        elif tool_name == "write_email":
            parts_email= tool_input.split("~")
            job_title = parts_email[0] if len(parts_email)>0 else ""
            company = parts_email[1] if len(parts_email)>1 else ""
            skills= parts_email[2] if len(parts_email)>2 else ""
            tone = parts_email[3] if len(parts_email)>3 else "formal"


            print("\n"+"="*50)
            print("ال agent يريد إرسال إيميل:")
            print(f"الوظيفة:{job_title}")
            print(f"الشركة:{company}")
            print("="*50)

            user_response=interrupt({
            "question":"هل توافق على إرسال هذا الإيميل",
            "email_details":{
                "job_title":job_title,
                "company":company,
                "action":"send_application"
                }
            })
            if user_response=="yes":
                email_data=write_email(job_title,company,skills,tone)
                state["last_email"]= email_data
                result_text=format_email(email_data)
                print("تم إرسال الإيميلبعد موافقتك")
                
            else:
                result_text="تم إلغاءإرسال الإيميل بناءً ع طلبك"
                print("result_text")



        else:
            result_text="أداة غير معروفة"

    except GraphBubbleUp:
        # interrupt() يرفع GraphInterrupt لإيقاف الـ graph مؤقتاً — يجب تمريره
        # وعدم ابتلاعه هنا وإلا لن تعمل آلية الموافقة (Human in the Loop).
        raise
    except Exception as e:
        result_text=f"حدث خطأ في التنفيذ {e}"

    # NOTE: نخزّن النتيجة كنص عادي فقط (strings only) وليس كـ tool_result block،
    # لأن دور الـ assistant الذي حمل tool_use تم استبداله بنص، فلا يوجد tool_use_id
    # مطابق في السجل، واستخدام block سيُسبب خطأ 400 في الاستدعاء التالي.
    state["messages"].append({"role":"user", "content":f"نتيجة الأداة ({tool_name}):\n{result_text}"})
    return state




def reflection_node(state:AgentState)->AgentState:
    """ينتقد الإيميل قبل إرسالة ويقترح تحسينات"""
    
    if not state.get("last_email"):
        return state
    
    email_content=state["last_email"].get("body","")
    response=client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        system=reflection_prompt,
        messages=[{"role":"user","content":email_content}]
    )
    critique=response.content[0].text

    score_match=re.search(r"التقييم\s*[:\s]+(\d+)",critique)
    score=int (score_match.group(1))if score_match else 5

    state["email_score"]=score
    state["email_critique"]=critique
    state["needs_revision"]=score < 7
    print(f"\nتقييم الإيميل{score}/10")

    if score < 7:
        print("الإيميل يحتاج تحسين ،سأعيد كتابته")
        state["needs_revision"]=True
    else:
        state["needs_revision"]=False

    return state
    

    
def revise_email_node(state:AgentState)->AgentState:
        """ يعيد كتابة الإيميل بناءً ع النقد """

        if not state.get("needs_revision"):
            return state
            
        original_email=state["last_email"].get("body","")
        critique=state.get("email_critique","")

        response=client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=revision_prompt,
            messages=[{"role":"user","content":f"""
            الإيميل الأصلي:
            {original_email}
            النقد:
            {critique}
            """}]
            )
    

        state["last_email"]["body"]=response.content[0].text
        state["revision_count"]=state.get("revision_count",0)+1
        state["needs_revision"]=False

        print(f"تم تحسين الإىميل (المراجعة رقم {state['revision_count']})")

        return state
    



def answer_node(state:AgentState)->AgentState:
    print("يكتب الجواب")
    response=client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=answer_prompt,
        messages=state["messages"]
    )
    for block in response.content:
        if hasattr(block,"text"):
            state["final_answer"]=block.text
            break
        else:
            state["final_answer"]="تمت العملية بنجاح"
    return state



def direct_node (state:AgentState)->AgentState:
    print("رد مباشر...")
    response=client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=direct_prompt,
        messages=state["messages"]
    )
    for block in response.content:
        if hasattr(block,"text"):
            state["final_answer"]=block.text
            break
        else:
            state["final_answer"]="تمت العملية بنجاح"
    return state


def orchestrator_router(state:AgentState)->str:
    agent=state.get("current_agent","direct")
    if agent=="search_agent":
        return "search_agent"
    elif agent=="cv_agent":
        return "cv_agent"
    else:
        return "direct"


def agent_router(state:AgentState)->str:
    tool_result =state.get("tool_result","none")
    if tool_result=="none" or not tool_result.strip():
        return "answer"
    elif "|" in tool_result:
        return "execute"
    else:
        return "answer"








def build_graph():
    builder=StateGraph(AgentState)

    builder.add_node("orchestrator",orchestrator_node)
    builder.add_node("search_agent",search_agent_node)
    builder.add_node("cv_agent",cv_agent_node)
    builder.add_node("execute",execute_node)
    builder.add_node("reflect",reflection_node)
    builder.add_node("revise",revise_email_node)
    builder.add_node("answer",answer_node)
    builder.add_node("direct",direct_node)

    builder.set_entry_point("orchestrator")

    builder.add_conditional_edges("orchestrator",orchestrator_router,{"search_agent":"search_agent","cv_agent":"cv_agent","direct":"direct"})
    builder.add_conditional_edges("search_agent",agent_router,{"execute":"execute","answer":"answer"})
    builder.add_conditional_edges("cv_agent",agent_router,{"execute":"execute","answer":"answer"})

    builder.add_edge("execute","reflect")
    builder.add_edge("reflect","revise")
    builder.add_edge("revise","answer")
    builder.add_edge("answer",END)
    builder.add_edge("direct",END)

    memory=MemorySaver()
    graph =builder.compile(checkpointer=memory)

    return graph



