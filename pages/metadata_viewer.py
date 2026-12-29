# pages/metadata_viewer.py
import streamlit as st
import pandas as pd
from metadata import get_metadata


def show():
    st.markdown("""
    <style>
        .meta-header {
            font-size: 1.8rem;
            font-weight: 700;
            color: #2E86AB;
            padding: 0.5rem 0;
            border-bottom: 2px solid #2E86AB;
            margin-bottom: 1.5rem;
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<h1 class="meta-header">📚 元数据字典（数据地图）</h1>', unsafe_allow_html=True)

    st.info("📖 本页面展示系统中所有核心数据表的元数据信息，包括字段名称、数据类型、说明、主外键约束等。")

    metadata = get_metadata()

    # 搜索筛选
    st.markdown("**🔍 搜索与筛选**")

    col1, col2 = st.columns([2, 1])
    with col1:
        search_term = st.text_input("搜索表名或字段描述", placeholder="输入关键字，如：part_code、零件...", label_visibility="collapsed")
    with col2:
        show_pk_only = st.checkbox("仅显示主键")
        show_fk_only = st.checkbox("仅显示外键")

    # 统计
    total_tables = len(metadata)
    total_fields = sum(len(info['字段']) for info in metadata.values())

    col1, col2 = st.columns(2)
    col1.metric("📋 总表数", total_tables)
    col2.metric("📊 总字段数", total_fields)

    st.markdown("---")

    # 选择要查看的表
    st.markdown("**📋 选择数据表**")

    table_names = list(metadata.keys())
    selected_tables = st.multiselect(
        "选择要查看的表（可多选）",
        options=table_names,
        default=table_names[:min(3, len(table_names))],
        format_func=lambda x: f"📋 {x}"
    )

    if not selected_tables:
        st.info("📭 请至少选择一个表查看其元数据")
        return

    st.markdown("---")

    # 展示每个表的元数据
    for table_name in selected_tables:
        info = metadata[table_name]

        st.markdown(f"### 📋 {table_name}")
        if info.get('表描述'):
            st.caption(info['表描述'])

        df = pd.DataFrame(info['字段'])

        df['主键'] = df['主键'].apply(lambda x: '✅' if x else '')
        df['外键'] = df['外键'].apply(lambda x: '🔗' if x else '')

        df = df.rename(columns={'名称': '字段名', '类型': '数据类型', '说明': '字段描述'})

        # 筛选
        if search_term:
            mask = df['字段名'].str.contains(search_term, case=False, na=False) | \
                   df['字段描述'].str.contains(search_term, case=False, na=False)
            df = df[mask]

        if show_pk_only:
            df = df[df['主键'] == '✅']

        if show_fk_only:
            df = df[df['外键'] == '🔗']

        if not df.empty:
            st.dataframe(
                df,
                width="stretch",
                hide_index=True,
                height=250,
                column_config={
                    "字段名": st.column_config.TextColumn("字段名", width="medium"),
                    "数据类型": st.column_config.TextColumn("数据类型", width="small"),
                    "字段描述": st.column_config.TextColumn("字段描述", width="large"),
                    "主键": st.column_config.TextColumn("主键", width="small"),
                    "外键": st.column_config.TextColumn("外键", width="small"),
                }
            )
        else:
            st.info(f"在表 {table_name} 中没有找到匹配的字段")

        st.markdown("---")

    st.markdown("""
    <div style="text-align: center; padding: 1rem; color: #6c757d; font-size: 0.85rem;">
        <p style="margin: 0;">© 2026 零件成本管理系统 | 元数据字典模块</p>
    </div>
    """, unsafe_allow_html=True)
