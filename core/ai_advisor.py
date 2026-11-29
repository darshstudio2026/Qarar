import os
import re
from typing import Dict, List, Optional
import pandas as pd
import requests


def _get_secret_key(provider: str, api_key: Optional[str]) -> Optional[str]:
    if api_key and api_key.strip():
        return api_key.strip()
    env_map = {"OpenAI": "OPENAI_API_KEY", "Gemini": "GEMINI_API_KEY", "Claude": "ANTHROPIC_API_KEY"}
    key_name = env_map.get(provider, "OPENAI_API_KEY")
    val = os.environ.get(key_name)
    if not val:
        try:
            import streamlit as st
            val = st.secrets.get(key_name)
        except Exception:
            val = None
    return val


def _call_llm(prompt: str, provider: str, api_key: Optional[str]) -> Optional[str]:
    key = _get_secret_key(provider, api_key)
    if not key:
        return None
    try:
        if provider == "OpenAI":
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": "gpt-4o-mini", "messages": [{"role": "user", "content": prompt}], "max_tokens": 400},
                timeout=12,
            )
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"]
        elif provider == "Gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
            resp = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=12,
            )
            if resp.status_code == 200:
                return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        elif provider == "Claude":
            resp = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": "claude-3-5-haiku-latest", "max_tokens": 400, "messages": [{"role": "user", "content": prompt}]},
                timeout=12,
            )
            if resp.status_code == 200:
                return resp.json()["content"][0]["text"]
    except Exception:
        return None
    return None


def generate_executive_summary(result: Dict, api_key: Optional[str] = None, provider: str = "OpenAI") -> str:
    if result.get("status") in ("ERROR", "INFEASIBLE"):
        bottlenecks = result.get("bottlenecks", [])
        b_text = "\n".join(f"- {b}" for b in bottlenecks) if bottlenecks else result.get("message", "")
        return (
            f"⚠️ **تنبيه تشغيلي:** تعذر إيجاد جدول زمني ممكن.\n\n"
            f"**الأسباب المكتشفة:**\n{b_text}\n\n"
            f"**التوصية التنفيذية:** قم بتمديد المواعيد النهائية، أو إضافة ساعات عمل إضافية، أو تعزيز المخزون."
        )

    makespan = result.get("makespan", 0)
    total_cost = result.get("total_cost", 0)
    util = result.get("utilization", 0)
    savings = result.get("estimated_savings", 0)
    bottlenecks = result.get("bottlenecks", [])

    rule_based = (
        f"### 🧠 الملخص التنفيذي الذكي\n"
        f"- **الكفاءة الزمنية:** تم جدولة جميع الطلبات بنجاح خلال **{makespan} ساعة** كحد أقصى للتسليم.\n"
        f"- **الأثر المالي:** التكلفة التشغيلية الإجمالية **{total_cost:,}**، مع وفر تقديري يبلغ **{savings:,}** مقارنة بالجدولة اليدوية.\n"
        f"- **استغلال الموارد:** بلغ متوسط استغلال الموارد **{util}%**.\n"
    )
    if bottlenecks:
        rule_based += "\n**⚠️ نقاط الاختناق والتنبيهات:**\n" + "\n".join(f"- {b}" for b in bottlenecks[:5])
    else:
        rule_based += "\n✅ **لا توجد اختناقات حرجة:** جميع الطلبات ضمن هوامش أمان مريحة."

    prompt = (
        f"أنت مستشار عمليات تنفيذية. لخص نتائج الجدولة التالية بالعربية في 4 نقاط موجزة وعملية:\n"
        f"- زمن التنفيذ الكلي: {makespan} ساعة\n"
        f"- التكلفة الإجمالية: {total_cost}\n"
        f"- نسبة استغلال الموارد: {util}%\n"
        f"- الوفر المقدر: {savings}\n"
        f"- التنبيهات: {bottlenecks}\n"
    )
    llm_resp = _call_llm(prompt, provider, api_key)
    return llm_resp if llm_resp else rule_based


def answer_question(question: str, result: Dict, api_key: Optional[str] = None, provider: str = "OpenAI") -> str:
    q = question.strip()
    if not q:
        return "يرجى كتابة سؤالك حول الخطة المثلى."

    if result.get("status") in ("ERROR", "INFEASIBLE"):
        return f"لا توجد خطة مثلى حالياً بسبب: {result.get('message', 'قيود غير قابلة للحل')}."

    prompt = (
        f"أنت مستشار عمليات لنظام قرار AI. أجب باختصار ودقة بالعربية على سؤال المدير التالي بناءً على البيانات:\n"
        f"السؤال: {q}\n"
        f"البيانات: الزمن={result.get('makespan')} ساعة، التكلفة={result.get('total_cost')}، "
        f"الاستغلال={result.get('utilization')}%، الوفر={result.get('estimated_savings')}، "
        f"الاختناقات={result.get('bottlenecks', [])[:5]}"
    )
    llm_resp = _call_llm(prompt, provider, api_key)
    if llm_resp:
        return llm_resp

    q_lower = q.lower()
    if any(w in q_lower for w in ["تكلفة", "سعر", "مالي", "وفر", "cost", "roi"]):
        return (
            f"💰 التكلفة التشغيلية الإجمالية هي **{result['total_cost']:,}** "
            f"(تكلفة إنتاج: {result.get('prod_cost', 0):,} + تكلفة تجهيز: {result.get('setup_cost', 0):,})، "
            f"والوفر التقديري مقارنة بالجدولة اليدوية هو **{result.get('estimated_savings', 0):,}**."
        )
    if any(w in q_lower for w in ["وقت", "زمن", "ساعة", "تسليم", "makespan", "time"]):
        return f"⏱️ إجمالي زمن التنفيذ الكلي (Makespan) هو **{result['makespan']} ساعة** بنسبة تسليم في الموعد 100%."
    if any(w in q_lower for w in ["اختناق", "مشكلة", "تحذير", "حرج", "bottleneck"]):
        b = result.get("bottlenecks", [])
        return "⚠️ **نقاط الاختناق:**\n" + "\n".join(f"- {x}" for x in b) if b else "✅ لا توجد اختناقات حرجة في الخطة الحالية."
    if any(w in q_lower for w in ["مورد", "استغلال", "كفاءة", "utilization", "resource"]):
        return f"📊 متوسط استغلال الموارد هو **{result['utilization']}%**."

    return (
        f"بناءً على الخطة المثلى: الزمن الكلي **{result['makespan']} ساعة**، "
        f"التكلفة **{result['total_cost']:,}**، واستغلال الموارد **{result['utilization']}%**."
    )


def execute_copilot_command(
    command: str,
    resources_df: pd.DataFrame,
    orders_df: pd.DataFrame,
    disabled_resources: Optional[List[str]] = None,
) -> Dict:
    """
    Expanded Interactive Copilot supporting:
    1. Adding urgent orders
    2. Disabling/enabling resources
    3. Adjusting overtime hours
    """
    cmd = command.strip()
    cmd_l = cmd.lower()
    disabled_list = list(disabled_resources or [])

    # 1. Disable / Enable resource
    if any(k in cmd_l for k in ["عطل", "أوقف", "disable", "شغل", "فعل", "enable"]):
        res_ids = resources_df["resource_id"].astype(str).tolist()
        target_res = next((rid for rid in res_ids if rid.lower() in cmd_l), None)
        if target_res:
            if any(k in cmd_l for k in ["عطل", "أوقف", "disable"]):
                if target_res not in disabled_list:
                    disabled_list.append(target_res)
                return {"action": "TOGGLE_RESOURCE", "orders_df": orders_df, "disabled_resources": disabled_list, "message": f"🛑 تم تعطيل المورد **{target_res}** وإعادة الجدولة."}
            else:
                disabled_list = [r for r in disabled_list if r != target_res]
                return {"action": "TOGGLE_RESOURCE", "orders_df": orders_df, "disabled_resources": disabled_list, "message": f"✅ تم إعادة تشغيل المورد **{target_res}**."}

    # 2. Adjust overtime
    if any(k in cmd_l for k in ["إضافية", "اضافية", "overtime", "وردية"]):
        num_match = re.search(r"(\d+)", cmd_l)
        hrs = int(num_match.group(1)) if num_match else 4
        return {"action": "SET_OVERTIME", "orders_df": orders_df, "overtime_hours": hrs, "message": f"🕒 تم ضبط الساعات الإضافية إلى **{hrs} ساعة**."}

    # 3. Add urgent order
    if any(k in cmd_l for k in ["أضف", "اضف", "add", "طلب مستعجل", "urgent"]):
        dur_match = re.search(r"(\d+)\s*(ساعة|ساعات|h|hr|hrs|hours)?", cmd_l)
        dur = int(dur_match.group(1)) if dur_match else 4
        res_ids = resources_df["resource_id"].astype(str).tolist()
        target_res = next((rid for rid in res_ids if rid.lower() in cmd_l), res_ids[0] if res_ids else "R-01")

        new_id = f"VIP-{len(orders_df) + 101}"
        new_row = pd.DataFrame([{
            "order_id": new_id,
            "order_name": f"طلب مستعجل ({new_id})",
            "required_resource_id": target_res,
            "duration_hours": dur,
            "deadline_hour": max(dur + 4, 18),
            "material_id": orders_df["material_id"].iloc[0] if not orders_df.empty else "MAT-01",
            "material_qty": 5,
            "priority": 1,
        }])
        updated_orders = pd.concat([orders_df, new_row], ignore_index=True)
        return {
            "action": "ADD_ORDER",
            "orders_df": updated_orders,
            "message": f"✅ تم تنفيذ الأمر: إضافة **{new_id}** لمدة **{dur} ساعات** على المورد **{target_res}** وإعادة الجدولة.",
        }

    return {
        "action": "NONE",
        "orders_df": orders_df,
        "message": "💡 جرب: 'أضف طلب مستعجل لمدة 4 ساعات على R-01' أو 'عطل المورد R-02' أو 'زود ساعات إضافية 4'",
    }
