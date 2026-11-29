from datetime import datetime, timedelta
import io
import textwrap
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_option_menu import option_menu

from core.ai_advisor import answer_question, execute_copilot_command, generate_executive_summary
from core.data_adapter import get_industry_preset, load_from_url, load_uploaded_file
from core.risk_engine import run_monte_carlo_risk
from core.database import (
    get_optimization_history,
    get_or_create_demo_company,
    init_db,
    load_company_data,
    load_optimization_run,
    login_company,
    register_company,
    save_company_data,
    save_optimization_run,
)
from core.solver_engine import solve_schedule
from utils.report_generator import generate_excel_report, generate_html_report

# -----------------------------------------------------------------------------
# Page Config & Cairo Glassmorphism Arabic RTL Styling
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="قرار | Qarar AI — منصة دعم القرار المؤسسية",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    textwrap.dedent("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@700;800&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap');

    #MainMenu, footer, header, [data-testid="stToolbar"] { visibility: hidden; height: 0; }

    html, body, [class*="css"], .stApp, button, input, select, textarea, p, h1, h2, h3 {
        font-family: 'IBM Plex Sans Arabic', 'Cairo', sans-serif !important;
        -webkit-font-smoothing: antialiased;
    }
    [data-testid="stIconMaterial"], .material-symbols-rounded, .material-symbols-outlined {
        font-family: 'Material Symbols Rounded', 'Material Symbols Outlined', sans-serif !important;
    }
    html, body, [class*="css"], .stApp {
        background-color: #F6F7FB;
        color: #0F172A;
    }
    [data-testid="stAppViewContainer"] {
        direction: ltr !important;
        display: flex !important;
        flex-direction: row-reverse !important;
        width: 100vw !important;
        overflow-x: hidden !important;
    }
    section[data-testid="stSidebar"] {
        position: sticky !important;
        top: 0 !important;
        height: 100vh !important;
        flex: 0 0 225px !important;
        width: 225px !important;
        min-width: 225px !important;
        max-width: 225px !important;
        transform: none !important;
        background: #FFFFFF;
        border-left: 1px solid #E2E8F0 !important;
        border-right: none !important;
    }
    section[data-testid="stSidebar"][aria-expanded="false"] {
        display: none !important;
    }
    section[data-testid="stMain"] {
        flex: 1 1 auto !important;
        min-width: 0 !important;
        width: auto !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    [data-testid="stMainBlockContainer"], [data-testid="stSidebarContent"] {
        direction: rtl !important;
        text-align: right !important;
    }
    .block-container, [data-testid="stMainBlockContainer"] {
        padding: 1.2rem 1.6rem !important;
        max-width: 100% !important;
    }
    [data-testid="stSidebarContent"] {
        padding: 0.45rem 0.5rem !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        background: #E2E8F0;
        padding: 4px;
        border-radius: 12px;
        gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 9px;
        padding: 8px 18px;
        font-weight: 600;
        color: #475569;
    }
    .stTabs [aria-selected="true"] {
        background: #FFFFFF !important;
        color: #2563EB !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
    }
    .exec-header {
        background: rgba(255, 255, 255, 0.85);
        backdrop-filter: blur(18px);
        color: #0F172A;
        padding: 18px 26px;
        border-radius: 18px;
        margin-bottom: 22px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        border: 1px solid rgba(255, 255, 255, 0.85);
        box-shadow: 0 20px 40px -15px rgba(15, 23, 42, 0.08), 0 4px 12px -2px rgba(37, 99, 235, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.9);
    }
    .exec-badge {
        background-color: #ECFDF5;
        color: #059669;
        border: 1px solid #A7F3D0;
        padding: 6px 14px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 700;
    }
    .bento-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 16px;
        margin-bottom: 22px;
    }
    .bento-card {
        background: rgba(255, 255, 255, 0.88);
        backdrop-filter: blur(18px);
        border: 1px solid rgba(255, 255, 255, 0.85);
        border-radius: 16px;
        padding: 20px;
        box-shadow: 0 20px 40px -15px rgba(15, 23, 42, 0.08), 0 4px 12px -2px rgba(37, 99, 235, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.9);
        transition: all 0.35s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .bento-card:hover {
        transform: perspective(1000px) rotateX(1.5deg) translateY(-4px);
    }
    .bento-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
    }
    .bento-title { font-size: 0.85rem; color: #64748B; font-weight: 600; }
    .bento-icon {
        width: 36px; height: 36px; border-radius: 10px;
        display: flex; align-items: center; justify-content: center;
        font-size: 1.05rem;
    }
    .bento-val { font-size: 1.65rem; font-weight: 800; color: #0F172A; font-variant-numeric: tabular-nums; }
    .bento-delta {
        display: inline-block; margin-top: 6px; padding: 2px 10px;
        border-radius: 12px; font-size: 0.75rem; font-weight: 700;
        background: #EFF6FF; color: #2563EB;
    }
    .stButton > button {
        border-radius: 10px;
        border: 1px solid #CBD5E1;
        font-family: 'Cairo', sans-serif !important;
        font-weight: 700;
        padding: 8px 16px;
        transition: all 0.15s ease;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.12);
    }
    </style>
    """).strip(),
    unsafe_allow_html=True,
)


def render_bento_kpis(items):
    cards_html = "".join(
        f'<div class="bento-card"><div class="bento-top"><span class="bento-title">{it["title"]}</span><span class="bento-icon" style="background:{it["bg"]}; color:{it["fg"]};">{it["icon"]}</span></div><div class="bento-val">{it["value"]}</div><span class="bento-delta">{it["delta"]}</span></div>'
        for it in items
    )
    st.markdown(f'<div class="bento-grid">{cards_html}</div>', unsafe_allow_html=True)

EXEC_PALETTE = ["#4F46E5", "#0D9488", "#F59E0B", "#EC4899", "#06B6D4"]


def to_template_bytes(res_df: pd.DataFrame, ord_df: pd.DataFrame, stk_df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        res_df.to_excel(writer, sheet_name="Resources", index=False)
        ord_df.to_excel(writer, sheet_name="Orders", index=False)
        stk_df.to_excel(writer, sheet_name="Stock", index=False)
    return buf.getvalue()


init_db()

# -----------------------------------------------------------------------------
# Multi-Tenant Auth Gate (Login / Register / Quick Demo Guest Mode)
# -----------------------------------------------------------------------------
if "company" not in st.session_state:
    st.markdown(
        """
        <div class="exec-header">
            <div>
                <h2 style="margin:0; color:#fff;">⚡ قرار | Qarar AI</h2>
                <span style="color:#94A3B8; font-size:0.95rem;">منصة دعم القرار وجدولة العمليات الذكية — Enterprise SaaS</span>
            </div>
            <span class="exec-badge">الإصدار المؤسسي 3.0</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_auth1, col_auth2 = st.columns([1.2, 1])
    with col_auth1:
        auth_tab1, auth_tab2 = st.tabs(["🔐 تسجيل الدخول", "🏢 تسجيل شركة جديدة"])
        with auth_tab1:
            email_in = st.text_input("البريد الإلكتروني", key="login_email")
            pass_in = st.text_input("كلمة المرور", type="password", key="login_pass")
            if st.button("دخول إلى مساحة العمل", type="primary", use_container_width=True):
                ok, msg, comp = login_company(email_in, pass_in)
                if ok:
                    st.session_state["company"] = comp
                    st.rerun()
                else:
                    st.error(msg)
        with auth_tab2:
            cname_in = st.text_input("اسم الشركة / المؤسسة", key="reg_name")
            remail_in = st.text_input("البريد الإلكتروني الرسمي", key="reg_email")
            rpass_in = st.text_input("كلمة المرور", type="password", key="reg_pass")
            if st.button("إنشاء حساب شركة جديد", type="primary", use_container_width=True):
                if cname_in and remail_in and rpass_in:
                    ok, msg, comp = register_company(cname_in, remail_in, rpass_in)
                    if ok:
                        st.session_state["company"] = comp
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("يرجى تعبئة جميع الحقول.")

    with col_auth2:
        st.info("### 🚀 دخول سريع للتجربة (Quick Demo Mode)\nاستكشف كافة قدرات المنصة فوراً ببيانات نموذجية معزولة.")
        if st.button("⚡ دخول فوري كضيف (Demo Workspace)", use_container_width=True):
            st.session_state["company"] = get_or_create_demo_company()
            st.rerun()
    st.stop()

# -----------------------------------------------------------------------------
# Load Company Workspace Data from SQLite
# -----------------------------------------------------------------------------
company = st.session_state["company"]
cid = company["company_id"]

if "resources_df" not in st.session_state:
    loaded = load_company_data(cid)
    if loaded:
        st.session_state["resources_df"], st.session_state["orders_df"], st.session_state["stock_df"] = loaded
    else:
        r0, o0, s0 = get_industry_preset("مصنع تصنيع وتجميع")
        st.session_state["resources_df"], st.session_state["orders_df"], st.session_state["stock_df"] = r0, o0, s0
        save_company_data(cid, r0, o0, s0)

# -----------------------------------------------------------------------------
# Sidebar Navigation (streamlit-option-menu)
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        '<div style="display:flex;flex-direction:column;align-items:center;text-align:center;padding:6px 0 10px 0;">'
        '<svg width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" style="filter:drop-shadow(0 8px 16px rgba(79,70,229,0.28));">'
        '<defs>'
        '<linearGradient id="qTop" x1="0" y1="0" x2="64" y2="32" gradientUnits="userSpaceOnUse"><stop stop-color="#06B6D4"/><stop offset="1" stop-color="#4F46E5"/></linearGradient>'
        '<linearGradient id="qLeft" x1="0" y1="18" x2="32" y2="64" gradientUnits="userSpaceOnUse"><stop stop-color="#4F46E5"/><stop offset="1" stop-color="#1E1B4B"/></linearGradient>'
        '<linearGradient id="qRight" x1="32" y1="18" x2="64" y2="64" gradientUnits="userSpaceOnUse"><stop stop-color="#7C3AED"/><stop offset="1" stop-color="#4F46E5"/></linearGradient>'
        '</defs>'
        '<polygon points="32,4 58,19 32,34 6,19" fill="url(#qTop)"/>'
        '<polygon points="6,19 32,34 32,60 6,45" fill="url(#qLeft)"/>'
        '<polygon points="58,19 32,34 32,60 58,45" fill="url(#qRight)"/>'
        '<circle cx="32" cy="34" r="6" fill="#10B981" stroke="#FFFFFF" stroke-width="2"/>'
        '</svg>'
        '<div style="display:block;text-align:center;margin-top:8px;font-family:Cairo,sans-serif;font-size:34px;font-weight:900;line-height:1.1;background:linear-gradient(135deg,#1E1B4B 0%,#4F46E5 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">قرار</div>'
        '<span style="margin-top:4px;background:#EEF2FF;color:#4F46E5;font-size:0.7rem;font-weight:700;padding:2px 10px;border-radius:12px;border:1px solid #C7D2FE;">QARAR AI</span>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.caption(f"🏢 {company['company_name']} · **{company.get('plan_status', 'Enterprise')}**")

    selected_nav = option_menu(
        menu_title=None,
        options=[
            "مركز البيانات والربط",
            "غرفة العمليات المثلى",
            "محاكي السيناريوهات",
            "التنبؤ المالي والتقارير",
            "سجل القرارات السابقة",
        ],
        icons=["database", "cpu", "sliders", "graph-up-arrow", "clock-history"],
        default_index=0,
        styles={
            "container": {"padding": "2px !important", "margin": "0 !important", "background-color": "transparent"},
            "icon": {"color": "#4F46E5", "font-size": "14px"},
            "nav-link": {"font-family": "IBM Plex Sans Arabic", "font-size": "12.5px", "text-align": "right", "color": "#475569", "padding": "5px 8px", "margin": "1px 0", "border-radius": "8px", "--hover-color": "#F1F5F9"},
            "nav-link-selected": {"background-color": "#EEF2FF", "color": "#4F46E5", "font-weight": "700"},
        },
    )

    objective_mode = st.radio(
        "🎯 معيار التحسين:",
        ["أسرع وقت تسليم", "أقل تكلفة تشغيلية", "توازن ذكي"],
    )

    with st.expander("⚙️ إعدادات متقدمة"):
        shift_hours = st.select_slider("🕒 الورديات (ساعة/يوم)", options=[8, 12, 16, 24], value=24)
        default_start_date = (datetime.now() + timedelta(days=1)).date()
        start_date_in = st.date_input("📅 تاريخ البدء", value=default_start_date)
        start_dt = datetime.combine(start_date_in, datetime.min.time()).replace(hour=8, minute=0)
        ai_provider = st.selectbox("🤖 مزود AI", ["OpenAI", "Claude", "Gemini"])
        api_key = st.text_input("مفتاح API (اختياري)", type="password")

    if st.button("🚪 تسجيل الخروج", use_container_width=True):
        for k in ["company", "resources_df", "orders_df", "stock_df"]:
            st.session_state.pop(k, None)
        st.rerun()

# Top Executive Header Bar
st.markdown(
    f"""
    <div class="exec-header">
        <div>
            <h3 style="margin:0; color:#0F172A;">⚡ قرار | Qarar AI — {company['company_name']}</h3>
            <span style="color:#475569; font-size:0.85rem;">نظام الورديات: {shift_hours} ساعة/يوم | الهدف: {objective_mode.split('|')[0].strip()}</span>
        </div>
        <span class="exec-badge">● متصل ({company.get('plan_status', 'Enterprise')})</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Run Baseline Optimization
baseline_result = solve_schedule(
    st.session_state["resources_df"],
    st.session_state["orders_df"],
    st.session_state["stock_df"],
    objective_mode=objective_mode,
    shift_hours_per_day=shift_hours,
    overtime_hours=st.session_state.get("copilot_overtime", 0),
    disabled_resources=st.session_state.get("copilot_disabled", []),
    start_datetime=start_dt,
)

# =============================================================================
# VIEW 1: مركز البيانات والربط الذكي
# =============================================================================
if selected_nav == "مركز البيانات والربط":
    st.subheader("🔌 قوالب القطاعات الجاهزة (Plug & Play Presets)")
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        if st.button("🏭 مصنع تصنيع وتجميع", use_container_width=True):
            r, o, s = get_industry_preset("مصنع تصنيع وتجميع")
            st.session_state["resources_df"], st.session_state["orders_df"], st.session_state["stock_df"] = r, o, s
            save_company_data(cid, r, o, s)
            st.rerun()
    with p2:
        if st.button("🚚 شركة توزيع ولوجستيات", use_container_width=True):
            r, o, s = get_industry_preset("شركة توزيع ولوجستيات")
            st.session_state["resources_df"], st.session_state["orders_df"], st.session_state["stock_df"] = r, o, s
            save_company_data(cid, r, o, s)
            st.rerun()
    with p3:
        if st.button("👥 إدارة مشاريع وفرق عمل", use_container_width=True):
            r, o, s = get_industry_preset("إدارة مشاريع وفرق عمل")
            st.session_state["resources_df"], st.session_state["orders_df"], st.session_state["stock_df"] = r, o, s
            save_company_data(cid, r, o, s)
            st.rerun()
    with p4:
        tpl = to_template_bytes(
            st.session_state["resources_df"],
            st.session_state["orders_df"],
            st.session_state["stock_df"],
        )
        st.download_button(
            "📥 تحميل قالب Excel",
            data=tpl,
            file_name="qarar_template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    st.divider()
    col_up1, col_up2 = st.columns(2)
    with col_up1:
        uploaded = st.file_uploader("📤 رفع ملف الشركة (.xlsx / .csv) مع المطابقة الذكية للأعمدة", type=["xlsx", "csv"])
        if uploaded is not None:
            try:
                r_up, o_up, s_up, map_report = load_uploaded_file(uploaded)
                st.session_state["resources_df"], st.session_state["orders_df"], st.session_state["stock_df"] = r_up, o_up, s_up
                save_company_data(cid, r_up, o_up, s_up)
                st.success("✅ تم استيراد الملف وحفظه في قاعدة بيانات الشركة!")
                with st.expander("تفاصيل المطابقة الذكية للأعمدة"):
                    st.json(map_report)
            except Exception as exc:
                st.error(f"تعذر قراءة الملف: {exc}")
    with col_up2:
        gs_url = st.text_input("🔗 مزامنة حية مع Google Sheets / CSV URL", placeholder="https://docs.google.com/spreadsheets/d/...")
        if st.button("🔄 سحب البيانات من الرابط", use_container_width=True) and gs_url:
            try:
                o_url, url_map = load_from_url(gs_url)
                st.session_state["orders_df"] = o_url
                save_company_data(cid, st.session_state["resources_df"], o_url, st.session_state["stock_df"])
                st.success("✅ تمت المزامنة الحية للطلبات بنجاح!")
            except Exception as exc:
                st.error(f"تعذر السحب من الرابط: {exc}")

    gt1, gt2, gt3 = st.tabs(["الموارد | Resources", "الطلبات | Orders", "المخزون | Stock"])
    with gt1:
        ed_res = st.data_editor(st.session_state["resources_df"], num_rows="dynamic", use_container_width=True, key="ed_res")
        st.session_state["resources_df"] = ed_res.dropna(subset=["resource_id"]) if "resource_id" in ed_res.columns else ed_res
    with gt2:
        ed_ord = st.data_editor(st.session_state["orders_df"], num_rows="dynamic", use_container_width=True, key="ed_ord")
        st.session_state["orders_df"] = ed_ord.dropna(subset=["order_id"]) if "order_id" in ed_ord.columns else ed_ord
    with gt3:
        ed_stk = st.data_editor(st.session_state["stock_df"], num_rows="dynamic", use_container_width=True, key="ed_stk")
        st.session_state["stock_df"] = ed_stk.dropna(subset=["material_id"]) if "material_id" in ed_stk.columns else ed_stk

    if st.button("💾 حفظ التعديلات في قاعدة البيانات", type="primary"):
        save_company_data(cid, st.session_state["resources_df"], st.session_state["orders_df"], st.session_state["stock_df"])
        st.success("✅ تم حفظ بيانات الشركة بنجاح.")

# =============================================================================
# VIEW 2: غرفة العمليات المثلى
# =============================================================================
elif selected_nav == "غرفة العمليات المثلى":
    if baseline_result["status"] in ("ERROR", "INFEASIBLE"):
        st.error(baseline_result["message"])
        for b in baseline_result.get("bottlenecks", []):
            st.warning(f"⚠️ {b}")
    else:
        render_bento_kpis([
            {"title": "الطلبات المجدولة", "value": f"{len(baseline_result['schedule_df'])}", "delta": "100% التزام بالموعد", "icon": "📦", "bg": "#EFF6FF", "fg": "#2563EB"},
            {"title": "زمن التنفيذ الكلي", "value": f"{baseline_result['makespan']} ساعة", "delta": f"ورديات {shift_hours} س", "icon": "⏱️", "bg": "#ECFDF5", "fg": "#059669"},
            {"title": "التكلفة التشغيلية", "value": f"{baseline_result['total_cost']:,}", "delta": f"وفر {baseline_result['estimated_savings']:,}", "icon": "💰", "bg": "#FEF3C7", "fg": "#D97706"},
            {"title": "استغلال الموارد", "value": f"{baseline_result['utilization']}%", "delta": "كفاءة التشغيل", "icon": "⚙️", "bg": "#F3E8FF", "fg": "#7C3AED"},
        ])

        col_save1, col_save2 = st.columns([3, 1])
        with col_save1:
            run_label = st.text_input("اسم الخطة للحفظ في السجل:", value="خطة التشغيل القياسية")
        with col_save2:
            st.write("")
            if st.button("💾 حفظ في سجل القرارات", use_container_width=True):
                rid = save_optimization_run(cid, run_label, objective_mode, baseline_result)
                st.success(f"تم الحفظ برقم #{rid}")

        col_gantt, col_util = st.columns([2, 1])
        with col_gantt:
            st.subheader("📊 مخطط جانت الزمني (Real-Calendar Gantt)")
            fig_gantt = px.timeline(
                baseline_result["schedule_df"],
                x_start="تاريخ ووقت البدء",
                x_end="تاريخ ووقت الانتهاء",
                y="المورد",
                color="اسم الطلب",
                color_discrete_sequence=EXEC_PALETTE,
                hover_data=["رقم الطلب", "المدة الإجمالية (ساعة)", "هامش الأمان (ساعة)", "التكلفة التشغيلية"],
            )
            fig_gantt.update_yaxes(autorange="reversed")
            fig_gantt.update_layout(
                template="plotly_white",
                font=dict(family="Cairo", color="#0F172A"),
                xaxis=dict(gridcolor="#F1F5F9"),
                yaxis=dict(gridcolor="#F1F5F9"),
                xaxis_title="التاريخ والوقت",
                yaxis_title="المورد",
                height=380,
            )
            st.plotly_chart(fig_gantt, use_container_width=True)

        with col_util:
            st.subheader("⚙️ استغلال الموارد (%)")
            fig_util = px.bar(
                baseline_result["utilization_df"],
                x="المورد",
                y="نسبة الاستغلال (%)",
                color="نسبة الاستغلال (%)",
                color_continuous_scale=["#3B82F6", "#0F172A"],
            )
            fig_util.update_layout(
                template="plotly_white",
                font=dict(family="Cairo", color="#0F172A"),
                xaxis=dict(gridcolor="#F1F5F9"),
                yaxis=dict(gridcolor="#F1F5F9"),
                height=380,
            )
            st.plotly_chart(fig_util, use_container_width=True)

        st.subheader("🌐 الفضاء التشغيلي خماسي الأبعاد (5D Operational Hyper-Space)")
        fig_5d = px.scatter_3d(
            baseline_result["schedule_df"],
            x="وقت البدء (ساعة)",
            y="المورد",
            z="التكلفة التشغيلية",
            size="المدة الإجمالية (ساعة)",
            color="هامش الأمان (ساعة)",
            hover_name="اسم الطلب",
            color_continuous_scale="Viridis",
            title="تحليل 5D: البدء × المورد × التكلفة × المدة (الحجم) × هامش الأمان (اللون)",
        )
        fig_5d.update_layout(template="plotly_white", font=dict(family="Cairo", color="#0F172A"), height=450)
        st.plotly_chart(fig_5d, use_container_width=True)

        st.divider()
        col_ai, col_bn = st.columns([2, 1])
        with col_ai:
            st.markdown(generate_executive_summary(baseline_result, api_key=api_key, provider=ai_provider))
            user_q = st.text_input("💬 اسأل المستشار الذكي أو أعطه أمراً (مثال: أضف طلب مستعجل لمدة 4 ساعات على R-01):")
            if user_q:
                if any(k in user_q.lower() for k in ["أضف", "اضف", "add", "طلب مستعجل", "عطل", "أوقف", "شغل", "إضافية", "اضافية", "overtime"]):
                    cop = execute_copilot_command(
                        user_q,
                        st.session_state["resources_df"],
                        st.session_state["orders_df"],
                        disabled_resources=st.session_state.get("copilot_disabled", []),
                    )
                    if cop["action"] == "ADD_ORDER":
                        st.session_state["orders_df"] = cop["orders_df"]
                        save_company_data(cid, st.session_state["resources_df"], cop["orders_df"], st.session_state["stock_df"])
                        st.success(cop["message"])
                        st.rerun()
                    elif cop["action"] == "TOGGLE_RESOURCE":
                        st.session_state["copilot_disabled"] = cop["disabled_resources"]
                        st.success(cop["message"])
                        st.rerun()
                    elif cop["action"] == "SET_OVERTIME":
                        st.session_state["copilot_overtime"] = cop["overtime_hours"]
                        st.success(cop["message"])
                        st.rerun()
                    else:
                        st.info(cop["message"])
                else:
                    st.info(answer_question(user_q, baseline_result, api_key=api_key, provider=ai_provider))
        with col_bn:
            st.subheader("🚨 كاشف الاختناقات")
            bns = baseline_result.get("bottlenecks", [])
            if bns:
                for b in bns:
                    st.warning(b)
            else:
                st.success("✅ لا توجد اختناقات حرجة.")

# =============================================================================
# VIEW 3: محاكي السيناريوهات
# =============================================================================
elif selected_nav == "محاكي السيناريوهات":
    st.subheader("🎛️ محاكاة الاضطرابات والنمو (What-If Simulator)")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        demand_surge = st.slider("تغير حجم الطلب (%)", -30, 100, 0, step=10)
    with c2:
        overtime = st.slider("ساعات إضافية (Overtime)", 0, 24, 0, step=2)
    with c3:
        stock_pct = st.slider("توافر المخزون (%)", 20, 150, 100, step=10)
    with c4:
        all_res_ids = st.session_state["resources_df"]["resource_id"].astype(str).tolist()
        disabled_res = st.multiselect("تعطيل موارد (صيانة/عطل)", options=all_res_ids)

    sim_result = solve_schedule(
        st.session_state["resources_df"],
        st.session_state["orders_df"],
        st.session_state["stock_df"],
        objective_mode=objective_mode,
        overtime_hours=overtime,
        disabled_resources=disabled_res,
        demand_multiplier=1.0 + (demand_surge / 100.0),
        stock_multiplier=stock_pct / 100.0,
        shift_hours_per_day=shift_hours,
    )

    st.divider()
    if sim_result["status"] in ("ERROR", "INFEASIBLE"):
        st.error(f"❌ السيناريو غير قابل للتنفيذ: {sim_result['message']}")
    elif baseline_result["status"] not in ("ERROR", "INFEASIBLE"):
        d_time = sim_result["makespan"] - baseline_result["makespan"]
        d_cost = sim_result["total_cost"] - baseline_result["total_cost"]
        d_util = round(sim_result["utilization"] - baseline_result["utilization"], 1)

        s1, s2, s3 = st.columns(3)
        s1.metric("زمن التنفيذ (السيناريو)", f"{sim_result['makespan']} ساعة", delta=f"{d_time:+} ساعة", delta_color="inverse")
        s2.metric("التكلفة (السيناريو)", f"{sim_result['total_cost']:,}", delta=f"{d_cost:+,}", delta_color="inverse")
        s3.metric("استغلال الموارد", f"{sim_result['utilization']}%", delta=f"{d_util:+}%")
        st.dataframe(sim_result["schedule_df"], use_container_width=True)

    st.divider()
    st.subheader("🎲 تحليل المخاطر بالمحاكاة العشوائية (Monte Carlo AI Auto-Pilot)")
    if st.button("⚡ تشغيل 30 محاكاة مخاطر تلقائية", use_container_width=True):
        with st.spinner("جاري تشغيل 30 سيناريو عشوائي لقياس موثوقية التسليم..."):
            mc = run_monte_carlo_risk(
                st.session_state["resources_df"],
                st.session_state["orders_df"],
                st.session_state["stock_df"],
                objective_mode=objective_mode,
                shift_hours_per_day=shift_hours,
                n_simulations=30,
            )
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("احتمالية التسليم في الموعد", f"{mc['on_time_probability']}%")
        m2.metric("مستوى المخاطرة", mc["risk_level"])
        m3.metric("متوسط الزمن المتوقع", f"{mc['avg_makespan']} ساعة")
        m4.metric("التكلفة الحرجة (P95)", f"{mc['p95_cost']:,}")

# =============================================================================
# VIEW 4: التنبؤ المالي والتقارير
# =============================================================================
elif selected_nav == "التنبؤ المالي والتقارير":
    if baseline_result["status"] in ("ERROR", "INFEASIBLE"):
        st.warning("يرجى حل الخطة الأساسية أولاً لعرض التحليل المالي.")
    else:
        f1, f2, f3, f4 = st.columns(4)
        f1.metric("تكلفة الإنتاج", f"{baseline_result['prod_cost']:,}")
        f2.metric("تكلفة التجهيز (Setup)", f"{baseline_result['setup_cost']:,}")
        f3.metric("تكلفة الخمول المقدرة", f"{baseline_result['idle_cost']:,}")
        f4.metric("الوفر التقديري (ROI)", f"{baseline_result['estimated_savings']:,}")

        cost_df = pd.DataFrame([
            {"البند": "تكلفة الإنتاج", "القيمة": baseline_result["prod_cost"]},
            {"البند": "تكلفة التجهيز", "القيمة": baseline_result["setup_cost"]},
            {"البند": "تكلفة الخمول المقدرة", "القيمة": baseline_result["idle_cost"]},
        ])
        fig_cost = px.pie(
            cost_df,
            names="البند",
            values="القيمة",
            title="توزيع هيكل التكاليف التشغيلية",
            hole=0.45,
            color_discrete_sequence=["#0F172A", "#3B82F6", "#F59E0B"],
        )
        fig_cost.update_layout(template="plotly_white", font=dict(family="Cairo", color="#0F172A"))
        st.plotly_chart(fig_cost, use_container_width=True)

        e1, e2 = st.columns(2)
        with e1:
            st.download_button(
                "📊 تحميل التقرير التنفيذي الكامل (Excel)",
                data=generate_excel_report(baseline_result),
                file_name="qarar_executive_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        with e2:
            st.download_button(
                "📄 تحميل الملخص التنفيذي للطباعة (HTML)",
                data=generate_html_report(baseline_result).encode("utf-8"),
                file_name="qarar_executive_summary.html",
                mime="text/html",
                use_container_width=True,
            )

# =============================================================================
# VIEW 5: سجل القرارات السابقة | Decision History
# =============================================================================
elif selected_nav == "سجل القرارات السابقة":
    st.subheader("🕰️ سجل القرارات السابقة | Decision History")
    hist_df = get_optimization_history(cid)
    if hist_df.empty:
        st.info("لا توجد خطط محفوظة بعد. يمكنك حفظ أي خطة من تبويب 'غرفة العمليات المثلى'.")
    else:
        st.dataframe(hist_df, use_container_width=True)
        run_ids = hist_df["run_id"].tolist()
        selected_run = st.selectbox("اختر رقم الخطة لاستعراض تفاصيلها:", run_ids)
        if selected_run:
            loaded_run = load_optimization_run(selected_run)
            if loaded_run:
                st.write(f"**الخطة:** {loaded_run['run_name']} | **التاريخ:** {loaded_run['created_at']}")
                st.dataframe(loaded_run["schedule_df"], use_container_width=True)
