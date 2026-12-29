# app.py
import streamlit as st
from database import engine, Base


st.set_page_config(
    page_title="零件成本管理系统",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #2E86AB;
        padding: 0.5rem 0;
        border-bottom: 2px solid #2E86AB;
        margin-bottom: 1.5rem;
    }

    .card {
        background-color: white;
        border-radius: 10px;
        padding: 1.2rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        border: 1px solid #E8ECEF;
        margin-bottom: 1rem;
    }

    .card-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: #1A1A2E;
        margin-bottom: 0.8rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .footer {
        text-align: center;
        padding: 1.5rem;
        color: #6c757d;
        font-size: 0.85rem;
        border-top: 1px solid #E8ECEF;
        margin-top: 2rem;
    }

    .nav-btn {
        width: 100%;
        text-align: left;
        padding: 0.8rem 1rem;
        border-radius: 8px;
        margin-bottom: 0.3rem;
        border: none;
        background: transparent;
        cursor: pointer;
        font-size: 0.95rem;
        transition: all 0.2s;
    }

    .nav-btn:hover {
        background-color: rgba(46,134,171,0.1);
    }

    .nav-btn.active {
        background-color: #2E86AB;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# 初始化数据库
Base.metadata.create_all(engine)

# 页面映射
PAGES = {
    "home": "🏠 首页",
    "config": "⚙️ 配置数据管理",
    "parts": "🔩 零件管理",
    "bom": "📦 BOM管理",
    "cost": "💰 成本计算与分析",
    "metadata": "📚 元数据字典",
    "llm": "🤖 LLM助手"
}

# 侧边栏导航
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 1rem 0;">
        <h2 style="color: #2E86AB; margin: 0;">🏭</h2>
        <h4 style="color: #1A1A2E; margin: 0.5rem 0;">成本管理系统</h4>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # 导航按钮
    current_page = st.session_state.get('current_page', 'home')

    for key, label in PAGES.items():
        is_active = current_page == key
        css_class = "nav-btn active" if is_active else "nav-btn"
        col1, col2 = st.columns([4, 1])
        with col1:
            if st.button(f"{label}", key=f"nav_{key}", width="stretch"):
                st.session_state['current_page'] = key
                st.rerun()
        with col2:
            if is_active:
                st.markdown("◀", unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("""
    <div style="text-align: center; color: #6c757d; font-size: 0.75rem; padding: 0.5rem;">
        <p style="margin: 0;">零件成本管理系统</p>
        <p style="margin: 0.3rem 0 0 0;">版本 1.0.0</p>
    </div>
    """, unsafe_allow_html=True)

# 路由处理
current_page = st.session_state.get('current_page', 'home')

if current_page == "home":
    st.markdown('<h1 class="main-header">🏭 零件成本管理系统</h1>', unsafe_allow_html=True)

    st.markdown("""
    <div class="card">
        <div class="card-header">📖 欢迎使用零件成本管理系统</div>
        <p style="color: #495057; line-height: 1.8;">
            本系统提供完整的零件主数据管理、BOM（物料清单）管理、成本计算与分析功能。
            通过左侧导航栏可以访问各个功能模块。
        </p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    cards = [
        ("⚙️ 配置数据管理", "管理货币、单位、物料类型、区域等基础配置数据"),
        ("🔩 零件主数据", "维护零件信息、搜索筛选、编辑删除等操作"),
        ("📦 BOM管理", "树形结构展示物料清单，支持多版本管理"),
        ("💰 成本计算与分析", "材料成本、制造成本、间接费用多维度分析"),
        ("📚 元数据字典", "数据表结构说明、主外键关系可视化"),
        ("🤖 LLM智能助手", "AI驱动的成本优化顾问，智能问答"),
    ]

    for i, (title, desc) in enumerate(cards):
        with [col1, col2, col3, col1, col2, col3][i]:
            st.markdown(f"""
            <div class="card">
                <div class="card-header">{title}</div>
                <p style="color: #6c757d; font-size: 0.9rem;">{desc}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("""
    <div class="footer">
        <p>© 2026 零件成本管理系统 | 基于 Streamlit 构建</p>
    </div>
    """, unsafe_allow_html=True)

elif current_page == "config":
    from pages import config_management
    config_management.show()
elif current_page == "parts":
    from pages import part_management
    part_management.show()
elif current_page == "bom":
    from pages import bom_management
    bom_management.show()
elif current_page == "cost":
    from pages import cost_analysis
    cost_analysis.show()
elif current_page == "metadata":
    from pages import metadata_viewer
    metadata_viewer.show()
elif current_page == "llm":
    from pages import llm_assistant
    llm_assistant.show()
