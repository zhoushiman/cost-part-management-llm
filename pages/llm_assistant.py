# pages/llm_assistant.py
import streamlit as st
import os
import html
import requests
import json
import crud
from database import Session, BOM


# 密钥从环境变量或本地 Streamlit secrets 读取，不写进源码。
ZHIPU_URL = os.getenv(
    "ZHIPU_API_URL", "https://open.bigmodel.cn/api/paas/v4/chat/completions"
)
ZHIPU_MODEL = os.getenv("ZHIPU_MODEL", "glm-4-flash")

PLATFORM = "zhipu"


def get_api_key():
    """读取智谱 API Key：优先环境变量，其次本地 st.secrets。"""
    key = os.getenv("ZHIPU_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("ZHIPU_API_KEY", "")).strip()
    except Exception:
        return ""


def get_llm_response(messages, platform=PLATFORM):
    if platform == "zhipu":
        return _call_zhipu(messages)
    return "未配置有效的 LLM 平台"


def _call_zhipu(messages):
    api_key = get_api_key()
    if not api_key:
        return "⚠️ 尚未配置 ZHIPU_API_KEY。请按 README 设置环境变量或本地 `.streamlit/secrets.toml`，无需把密钥写入源码。"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": ZHIPU_MODEL,
        "messages": messages,
        "max_tokens": 2048,
        "temperature": 0.7
    }
    try:
        response = requests.post(ZHIPU_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.Timeout:
        return "⏰ 请求超时，请稍后重试"
    except requests.exceptions.RequestException:
        return "❌ API 请求失败，请检查网络或大模型服务配置。"
    except (KeyError, json.JSONDecodeError):
        return "❌ 解析响应失败，请检查 API Key 是否有效"


def get_system_data_context():
    """获取系统数据，作为上下文注入给LLM"""
    context = []

    # 零件数据
    all_parts = crud.get_all_parts()
    all_parts = [p for p in all_parts if p is not None]
    if all_parts:
        parts_info = []
        for p in all_parts:
            if p and p.part_code:
                source = "自制" if p.is_self_made == 1 else "外购"
                ptype = {"PART": "零件", "SEMI": "半成品", "PRODUCT": "成品"}.get(p.part_type, "零件")
                cost = crud.get_cost_by_part(p.id)
                total_cost = f"¥{cost.total_cost:,.2f}" if cost and cost.total_cost else "未计算"
                parts_info.append(f"- {p.part_code} | {p.name} | {source} | {ptype} | 成本:{total_cost}")

        context.append(f"【零件列表】（共{len(all_parts)}个）：\n" + "\n".join(parts_info[:50]))  # 最多50条

    # BOM数据 - 完整层级结构
    def get_bom_tree(parent_id, level=0, visited=None):
        """递归获取BOM树"""
        visited = set() if visited is None else visited
        if parent_id in visited or level > 10:
            return []
        visited.add(parent_id)
        result = []
        # 默认成本快照按 1.0 版本计算，因此上下文也聚焦 1.0，避免多版本重复计量。
        boms = crud.get_boms_for_parent(parent_id, version="1.0")
        if not boms:
            return result
        for b in boms:
            if b and b.child:
                indent = "  " * level
                loss_pct = (b.loss_rate or 0) * 100
                result.append(
                    f"{indent}- {b.child.part_code} {b.child.name} "
                    f"(用量:{b.quantity}, 损耗:{loss_pct:.1f}%, 版本:{b.version})"
                )
                # 递归获取子级的子级
                child_boms = crud.get_boms_for_parent(b.child.id, version="1.0")
                if child_boms:
                    result.extend(get_bom_tree(b.child.id, level + 1, visited.copy()))
        return result

    bom_tree_lines = []
    # 获取所有父零件ID
    parent_ids = set()
    with Session() as session:
        for (parent_id,) in session.query(BOM.parent_part_id).distinct().all():
            if parent_id is not None:
                parent_ids.add(parent_id)
    
    for p in all_parts:
        if p and p.id:
            # 顶层零件：没有被其他零件引用为子件，或者类型是成品
            is_top = p.id not in parent_ids or p.part_type == "PRODUCT"
            if is_top:
                tree = get_bom_tree(p.id, 0)
                if tree:
                    bom_tree_lines.append(f"【{p.part_code} {p.name} 的BOM结构】")
                    bom_tree_lines.extend(tree)

    if bom_tree_lines:
        context.append(f"【BOM层级结构】（完整多级）：\n" + "\n".join(bom_tree_lines[:80]))

    return "\n\n".join(context) if context else "系统暂无数据"


def get_system_prompt():
    """生成带有系统数据的prompt"""
    data_context = get_system_data_context()

    return f"""你是一个零件成本管理专家助手。你可以帮助用户：
1. 分析零件成本构成，提出优化建议
2. 解释 BOM（物料清单）结构对成本的影响
3. 推荐降低材料成本、制造成本或间接费用的策略
4. 回答关于零件管理、成本计算的专业问题
5. 根据系统数据回答用户关于零件、BOM、成本的具体问题

【系统数据】
以下是你可以访问的系统数据，请基于这些数据回答用户问题：
{data_context}

【重要】
- 用户询问零件、BOM、成本时，请从上述数据中查找答案
- 如果数据中包含答案，请直接引用数据回答
- 如果数据中没有相关信息，请说明"根据系统数据，暂未找到相关信息"
- 不要说"我没有权限访问系统数据"或"我无法获取"之类的话，因为数据已经提供给你了
    - 用中文专业、清晰、简洁地回答"""


GREETING = (
    "你好！我是成本管理助手 💡\n\n我可以帮你：\n"
    "• 📊 分析零件成本构成\n• 🔧 提出成本优化建议\n"
    "• 📦 解释 BOM 结构影响\n• 💰 推荐降本策略\n\n"
    "请告诉我你想了解什么？"
)


def build_request_messages(history):
    """每次都重新读取当前数据库作为 system 上下文，不把旧快照存进会话历史。"""
    conversation = [
        {"role": m["role"], "content": m["content"]}
        for m in history
        if m.get("role") in ("user", "assistant") and m.get("content")
    ]
    return [{"role": "system", "content": get_system_prompt()}] + conversation


def show():
    st.markdown("""
    <style>
        .llm-header {
            font-size: 1.8rem;
            font-weight: 700;
            color: #2E86AB;
            padding: 0.5rem 0;
            border-bottom: 2px solid #2E86AB;
            margin-bottom: 1.5rem;
        }
        .chat-message {
            display: flex;
            margin-bottom: 1rem;
        }
        .chat-message.user {
            flex-direction: row-reverse;
        }
        .chat-avatar {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.2rem;
            flex-shrink: 0;
        }
        .chat-message.assistant .chat-avatar {
            background: linear-gradient(135deg, #2E86AB 0%, #1e6382 100%);
            color: white;
        }
        .chat-message.user .chat-avatar {
            background: linear-gradient(135deg, #28a745 0%, #1e7e34 100%);
            color: white;
        }
        .chat-bubble {
            max-width: 75%;
            padding: 0.8rem 1rem;
            border-radius: 12px;
            line-height: 1.6;
            font-size: 0.95rem;
        }
        .chat-message.assistant .chat-bubble {
            background-color: white;
            color: #1A1A2E;
            margin-left: 0.8rem;
            border: 1px solid #E8ECEF;
        }
        .chat-message.user .chat-bubble {
            background: linear-gradient(135deg, #2E86AB 0%, #1e6382 100%);
            color: white;
            margin-right: 0.8rem;
        }
        .loading-dots {
            display: inline-flex;
            gap: 4px;
        }
        .loading-dots span {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: #2E86AB;
            animation: bounce 1.4s infinite ease-in-out;
        }
        .loading-dots span:nth-child(1) { animation-delay: -0.32s; }
        .loading-dots span:nth-child(2) { animation-delay: -0.16s; }
        @keyframes bounce {
            0%, 80%, 100% { transform: scale(0); }
            40% { transform: scale(1); }
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<h1 class="llm-header">🤖 LLM 智能助手</h1>', unsafe_allow_html=True)

    platform_names = {"zhipu": f"智谱AI（{ZHIPU_MODEL}）"}
    st.caption(f"🔌 当前平台：{platform_names.get(PLATFORM, PLATFORM)}")
    if not get_api_key():
        st.info(
            "当前为未配置密钥状态。请设置环境变量 `ZHIPU_API_KEY`，"
            "或在本地 `.streamlit/secrets.toml` 中配置；页面其余管理功能不受影响。"
        )

    # 初始化聊天历史
    if "llm_messages" not in st.session_state:
        st.session_state.llm_messages = [
            {"role": "assistant", "content": GREETING}
        ]

    # 聊天消息显示
    st.markdown('<div style="max-height: 400px; overflow-y: auto; padding: 1rem; background-color: #f8f9fa; border-radius: 12px; margin-bottom: 1rem;">', unsafe_allow_html=True)
    for msg in st.session_state.llm_messages:
        if msg["role"] in ["user", "assistant"]:
            avatar = "👤" if msg["role"] == "user" else "🤖"
            safe_content = html.escape(str(msg["content"])).replace("\n", "<br>")
            st.markdown(f"""
            <div class="chat-message {msg['role']}">
                <div class="chat-avatar">{avatar}</div>
                <div class="chat-bubble">{safe_content}</div>
            </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # 底部按钮区
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("🗑️ 清空对话历史", width="stretch", type="primary"):
            st.session_state.llm_messages = [
                {"role": "assistant", "content": "对话已重置。有什么我可以帮你的吗？💡"}
            ]
            st.rerun()
    with col2:
        st.write("")  # 占位

    # 快捷提问
    st.markdown("**📌 快捷提问**")
    quick_questions = [
        "列出所有零件及其成本",
        "哪些零件成本最高？",
        "分析BOM结构",
        "如何降低材料成本？",
        "自制件vs外购件成本对比",
        "成本构成比例是多少？",
    ]
    cols = st.columns(3)
    for i, question in enumerate(quick_questions):
        with cols[i % 3]:
            if st.button(f"💬 {question}", key=f"quick_{i}", width="stretch"):
                st.session_state.llm_messages.append({"role": "user", "content": question})
                with st.spinner("🤖 思考中..."):
                    reply = get_llm_response(build_request_messages(st.session_state.llm_messages))
                st.session_state.llm_messages.append({"role": "assistant", "content": reply})
                st.rerun()

    # 用户输入
    prompt = st.chat_input("请输入你的问题")

    if prompt:
        st.session_state.llm_messages.append({"role": "user", "content": prompt})
        with st.spinner("🤖 思考中..."):
            reply = get_llm_response(build_request_messages(st.session_state.llm_messages))
        st.session_state.llm_messages.append({"role": "assistant", "content": reply})
        st.rerun()

    # 侧边栏
    with st.sidebar:
        st.markdown("---")
        st.caption("© 2026 零件成本管理系统")

    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 1rem; color: #6c757d; font-size: 0.85rem;">
        <p style="margin: 0;">© 2026 零件成本管理系统 | LLM智能助手模块</p>
    </div>
    """, unsafe_allow_html=True)
