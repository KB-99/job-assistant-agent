
from agent import build_graph
import json
from langgraph.types import Command


graph=build_graph()

config={"configurable":{"thread_id":"user_123"}}

if __name__== "__main__":

    print("\n مساعد التوظيف الذكي ")
    print("="*40)
    print("يمكنك:")
    print("البحث عن الوظايف")
    print("تحليل الcv")
    print("مطابقة الcv")
    print("="*40)

    history=[]

    while True:
        try:
            user_input=input("انت:").strip()
            if user_input=="خروج":
                break
            if not user_input:
                continue

            history.append({"role":"user","content":user_input})
            if len(history)>10:
                history = history[-10:]

            result=graph.invoke({
                "messages":history,
                "tool_result":"",
                "final_answer":"",
                "cv_data":{},
                "current_agent":"",
                "last_email":{}
            }, config= config)

            # graph.invoke يرجّع dict عادي؛ عند وجود interrupt يحتوي على مفتاح __interrupt__
            if result.get("__interrupt__"):
                interrupt_data=result["__interrupt__"][0].value
                print(f"\n {interrupt_data['question']}")
                user_decision=input("(yes/no):").strip().lower()
                result= graph.invoke(Command(resume=user_decision),config=config)

            reply=result.get("final_answer","")
            history.append({"role":"assistant","content":reply})
            
            print(f"\n المساعد:{reply}\n")

        except KeyboardInterrupt:
            print("\n مع السلامة")
            break
        except Exception as e :
            print (f"حدث خطأ :{e}\n")
            continue