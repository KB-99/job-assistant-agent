import uuid

import streamlit as st
from pypdf import PdfReader
from langgraph.types import Command

from agent import build_graph
from cv_analyzer import extract_skills_from_cv

st.set_page_config(page_title="مساعد التوظيف الذكي", page_icon="💼", layout="centered")


# ---------------------------------------------------------------------------
# تهيئة الـ graph (مرة واحدة) وحالة الجلسة
# ---------------------------------------------------------------------------
@st.cache_resource
def get_graph():
    return build_graph()


graph = get_graph()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "chat" not in st.session_state:
    st.session_state.chat = []          # للعرض: [{"role","content"}]
if "history" not in st.session_state:
    st.session_state.history = []       # الرسائل المرسلة للـ graph
if "cv_data" not in st.session_state:
    st.session_state.cv_data = {}
if "pending_interrupt" not in st.session_state:
    st.session_state.pending_interrupt = None

config = {"configurable": {"thread_id": st.session_state.thread_id}}


# ---------------------------------------------------------------------------
# أدوات مساعدة
# ---------------------------------------------------------------------------
def pdf_to_text(uploaded_file) -> str:
    reader = PdfReader(uploaded_file)
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def render_result(result: dict):
    """يعرض الجواب النهائي + الإيميل (إن وُجد) في واجهة الدردشة."""
    reply = result.get("final_answer") or "تمت العملية."
    st.session_state.chat.append({"role": "assistant", "content": reply})
    st.session_state.history.append({"role": "assistant", "content": reply})

    email = result.get("last_email")
    if email and email.get("body"):
        st.session_state.chat.append({
            "role": "assistant",
            "content": "✉️ الإيميل المقترح (استخدم زر النسخ في أعلى الصندوق):",
            "email": email,
        })


def run_graph(payload):
    """يستدعي الـ graph ويتعامل مع interrupt (الموافقة على الإيميل)."""
    result = graph.invoke(payload, config=config)
    if result.get("__interrupt__"):
        st.session_state.pending_interrupt = result["__interrupt__"][0].value
    else:
        render_result(result)


# ---------------------------------------------------------------------------
# الشريط الجانبي: رفع الـ CV
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("📄 السيرة الذاتية")
    uploaded = st.file_uploader("ارفع الـ CV بصيغة PDF", type="pdf")
    if uploaded is not None and st.button("تحليل الـ CV", use_container_width=True):
        with st.spinner("يتم تحليل الـ CV..."):
            text = pdf_to_text(uploaded)
            st.session_state.cv_data = extract_skills_from_cv(text)
        st.success("تم تحليل الـ CV ✅")

    if st.session_state.cv_data:
        cv = st.session_state.cv_data
        st.subheader("المهارات المستخرجة")
        st.write(f"**المسمى:** {cv.get('current_title', 'غير محدد')}")
        st.write(f"**سنوات الخبرة:** {cv.get('years_experience', 0)}")
        skills = cv.get("skills", [])
        if skills:
            st.write(" ".join(f"`{s}`" for s in skills))

    if st.button("🗑️ محادثة جديدة", use_container_width=True):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.chat = []
        st.session_state.history = []
        st.session_state.pending_interrupt = None
        st.rerun()


# ---------------------------------------------------------------------------
# الواجهة الرئيسية
# ---------------------------------------------------------------------------
st.title("💼 مساعد التوظيف الذكي")
st.caption("ابحث عن الوظائف · طابق سيرتك الذاتية · اكتب رسائل التقديم")

# عرض سجل المحادثة
for msg in st.session_state.chat:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("email"):
            email = msg["email"]
            st.code(
                f"الموضوع: {email.get('subject', '')}\n\n{email.get('body', '')}",
                language=None,
            )

# واجهة الموافقة على الإيميل (Human in the Loop)
if st.session_state.pending_interrupt:
    data = st.session_state.pending_interrupt
    details = data.get("email_details", {})
    st.warning(f"⚠️ {data.get('question', 'هل توافق؟')}")
    st.info(
        f"**الوظيفة:** {details.get('job_title', '')}  \n"
        f"**الشركة:** {details.get('company', '')}"
    )
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ موافقة", use_container_width=True):
            st.session_state.pending_interrupt = None
            with st.spinner("يتم إنشاء الإيميل..."):
                run_graph(Command(resume="yes"))
            st.rerun()
    with col2:
        if st.button("❌ رفض", use_container_width=True):
            st.session_state.pending_interrupt = None
            with st.spinner("يتم الإلغاء..."):
                run_graph(Command(resume="no"))
            st.rerun()

# إدخال المستخدم
prompt = st.chat_input("اكتب رسالتك هنا...")
if prompt and not st.session_state.pending_interrupt:
    st.session_state.chat.append({"role": "user", "content": prompt})
    st.session_state.history.append({"role": "user", "content": prompt})
    if len(st.session_state.history) > 10:
        st.session_state.history = st.session_state.history[-10:]

    with st.spinner("يفكر..."):
        run_graph({
            "messages": list(st.session_state.history),
            "tool_result": "",
            "final_answer": "",
            "cv_data": st.session_state.cv_data,
            "current_agent": "",
            "last_email": {},
        })
    st.rerun()
