# pages/bom_management.py
import streamlit as st
import crud
import pandas as pd
from database import Session, Part
from sqlalchemy.orm import joinedload


def render_bom_tree_display(tree, level=0):
    """渲染BOM树结构（只读显示）"""
    for i, node in enumerate(tree):
        if not node:
            continue
        part = node.get('part')
        if not part:
            continue

        is_last_child = (i == len(tree) - 1)

        colors = {0: "#2E86AB", 1: "#17a2b8", 2: "#6c757d"}
        level_color = colors.get(level, "#adb5bd")

        source_icon = "🏭" if (part.is_self_made == 1) else "🛒"
        type_icons = {"PART": "🧩", "SEMI": "🔧", "PRODUCT": "📦"}
        type_icon = type_icons.get(part.part_type, "🧩")

        quantity = node.get('quantity', 0)
        loss_rate = node.get('loss_rate', 0)

        if level == 0:
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {level_color}22 0%, {level_color}11 100%);
                border-left: 4px solid {level_color};
                padding: 0.8rem 1rem;
                margin: 0.3rem 0;
                border-radius: 8px;
            ">
                <span style="font-size: 1.2rem;">{type_icon}</span>
                <span style="font-weight: 700; color: {level_color}; font-size: 1.1rem;"> {part.part_code}</span>
                <span style="color: #495057;"> - {part.name}</span>
                <span style="margin-left: 1rem; background: {level_color}33; padding: 0.2rem 0.5rem; border-radius: 12px; font-size: 0.75rem;">{source_icon} ×{quantity}</span>
                <span style="margin-left: 0.3rem; background: #f8d7da; padding: 0.2rem 0.5rem; border-radius: 12px; font-size: 0.75rem;">损耗{loss_rate*100:.1f}%</span>
            </div>
            """, unsafe_allow_html=True)
        else:
            indent = "    " * level + ("└─ " if is_last_child else "├─ ")
            st.markdown(f"""
            <div style="
                background: white;
                border: 1px solid #e9ecef;
                padding: 0.6rem 1rem;
                margin: 0.2rem 0;
                border-radius: 6px;
                margin-left: {level * 1.5}rem;
            ">
                <span style="color: #6c757d; font-family: monospace;">{indent}</span>
                <span style="font-weight: 600; color: {level_color};">{type_icon} {part.part_code}</span>
                <span style="color: #495057;"> - {part.name}</span>
                <span style="margin-left: 0.5rem; font-size: 0.85rem;">{source_icon} ×{quantity}</span>
                <span style="margin-left: 0.3rem; font-size: 0.85rem; color: #6c757d;">损耗{loss_rate*100:.1f}%</span>
            </div>
            """, unsafe_allow_html=True)

        children = node.get('children')
        if children:
            render_bom_tree_display(children, level + 1)


def format_date(val):
    if val is None:
        return "-"
    if isinstance(val, str):
        return val[:10]
    try:
        return val.strftime("%Y-%m-%d")
    except:
        return str(val)[:10]


def show():
    st.markdown("""
    <style>
        .bom-header {
            font-size: 1.8rem;
            font-weight: 700;
            color: #2E86AB;
            padding: 0.5rem 0;
            border-bottom: 2px solid #2E86AB;
            margin-bottom: 1.5rem;
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<h1 class="bom-header">📦 BOM（物料清单）管理</h1>', unsafe_allow_html=True)

    if 'bom_success_msg' in st.session_state:
        st.success(st.session_state['bom_success_msg'])
        del st.session_state['bom_success_msg']
    if 'bom_error_msg' in st.session_state:
        st.error(st.session_state['bom_error_msg'])
        del st.session_state['bom_error_msg']

    st.info("💡 BOM结构：成品 → 半成品/组件 → 零件（多级嵌套）。选择父零件查看/添加子件。")

    parts_raw = crud.get_all_parts()
    parts = [p for p in parts_raw if p is not None and p.id is not None and p.part_code is not None]

    if not parts:
        st.info("📭 请先在零件管理中添加零件")
        return

    part_options = {}
    for p in parts:
        if p.id is not None:
            part_options[p.id] = f"{p.part_code} - {p.name}" if p.part_code and p.name else f"零件{p.id}"

    valid_ids = list(part_options.keys())
    if not valid_ids:
        st.info("📭 没有有效的零件可供选择")
        return

    # 处理从零件页面跳转过来的情况
    initial_part_id = st.session_state.get('selected_part_id_for_bom', None)
    if initial_part_id and initial_part_id in part_options:
        st.session_state['bom_current_part_id'] = initial_part_id
        st.session_state.pop('selected_part_id_for_bom', None)

    # 获取当前选择的父零件ID
    current_bom_part_id = st.session_state.get('bom_current_part_id', valid_ids[0])
    if current_bom_part_id not in valid_ids:
        current_bom_part_id = valid_ids[0]

    col1, col2 = st.columns([3, 1])

    with col1:
        part_id = st.selectbox(
            "选择父零件",
            options=valid_ids,
            format_func=lambda x: part_options.get(x, f"零件{x}"),
            index=valid_ids.index(current_bom_part_id) if current_bom_part_id in valid_ids else 0,
            key="bom_parent_select"
        )
        # 更新session_state
        if part_id != st.session_state.get('bom_current_part_id'):
            st.session_state['bom_current_part_id'] = part_id
            st.rerun()

    part = crud.get_part_by_id(part_id) if part_id else None

    with col2:
        st.write("")
        if st.button("⬅️ 返回零件列表", width="stretch"):
            st.session_state['current_page'] = 'parts'
            st.rerun()

    if part:
        source = "🏭 自制" if (part.is_self_made == 1) else "🛒 外购"
        type_name = {"PART": "零件", "SEMI": "半成品", "PRODUCT": "成品"}.get(part.part_type, part.part_type)
        st.success(f"✅ 当前零件：{part.part_code} - {part.name} ({source} | {type_name})")

    st.markdown("---")

    if not part:
        st.warning("零件不存在")
        return

    # BOM结构树
    st.markdown("**🌳 BOM 结构树**")

    # 显示根节点（当前父零件）
    type_icons = {"PART": "🧩", "SEMI": "🔧", "PRODUCT": "📦"}
    type_icon = type_icons.get(part.part_type, "🧩")
    source_icon = "🏭" if (part.is_self_made == 1) else "🛒"
    
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, #2E86AB22 0%, #2E86AB11 100%);
        border-left: 4px solid #2E86AB;
        padding: 0.8rem 1rem;
        margin: 0.3rem 0;
        border-radius: 8px;
    ">
        <span style="font-size: 1.2rem;">{type_icon}</span>
        <span style="font-weight: 700; color: #2E86AB; font-size: 1.1rem;"> {part.part_code}</span>
        <span style="color: #495057;"> - {part.name}</span>
        <span style="margin-left: 1rem; background: #2E86AB33; padding: 0.2rem 0.5rem; border-radius: 12px; font-size: 0.75rem;">{source_icon} 根节点</span>
    </div>
    """, unsafe_allow_html=True)

    tree = crud.get_bom_tree_with_bom_id(part_id, version=None)
    if tree:
        render_bom_tree_display(tree, level=1)

        total_items = sum(1 for _ in flatten_tree(tree))
        max_level = get_max_level(tree)

        col1, col2 = st.columns(2)
        col1.metric("📊 子件总数", total_items)
        col2.metric("📐 最大层级", max_level + 1)
    else:
        st.info("📭 该零件暂无子件。点击下方「添加子件」来创建BOM结构。")

    st.markdown("---")

    # 添加子件
    with st.expander("➕ 添加子件", expanded=False):
        with st.form("add_bom"):
            col1, col2 = st.columns(2)
            with col1:
                child_options = {p.id: f"{p.part_code} - {p.name}" for p in parts if p.id and p.id != part_id}

                if not child_options:
                    st.warning("⚠️ 没有其他零件可添加为子件")
                    child_id = None
                else:
                    child_id = st.selectbox(
                        "选择子零件 *",
                        options=list(child_options.keys()),
                        format_func=lambda x: child_options[x]
                    )

                quantity = st.number_input("用量 *", min_value=0.01, step=0.1, value=1.0)

            with col2:
                loss_rate = st.number_input("损耗率", min_value=0.0, max_value=1.0, step=0.01, value=0.0)
                effective_date = st.date_input("生效日期", value=None)

            st.caption("💡 提示：带 * 号的字段为必填项")

            col1, col2 = st.columns([1, 3])
            with col1:
                submitted = st.form_submit_button("✅ 添加子件", width="stretch", type="primary")
            with col2:
                if st.form_submit_button("🔄 重置", width="stretch"):
                    st.rerun()

            if submitted and child_id:
                try:
                    crud.create_bom(part_id, child_id, quantity, loss_rate=loss_rate)
                    st.session_state['bom_success_msg'] = "✅ 子件添加成功！"
                    st.rerun()
                except Exception as e:
                    st.session_state['bom_error_msg'] = f"❌ 添加失败：{e}"
                    st.rerun()

    st.markdown("---")

    # BOM明细表
    st.markdown("**📋 BOM 明细表**")

    boms = crud.get_boms_for_parent(part_id)
    if boms:
        data = []
        for bom in boms:
            child = bom.child if bom else None
            child_mt = child.material_type if child else None
            source = "🏭 自制" if (child and child.is_self_made == 1) else "🛒 外购"
            data.append({
                "BOM ID": bom.id if bom else 0,
                "子零件编码": child.part_code if child and child.part_code else "-",
                "子零件名称": child.name if child and child.name else "-",
                "来源": source,
                "物料类型": child_mt.name if child_mt and child_mt.name else "-",
                "用量": bom.quantity if bom and bom.quantity else 0,
                "损耗率": f"{(bom.loss_rate*100):.1f}%" if bom and bom.loss_rate else "0%",
                "生效日期": format_date(bom.effective_date) if bom else "-"
            })
        df = pd.DataFrame(data)

        st.dataframe(
            df,
            width="stretch",
            hide_index=True,
            height=300,
            column_config={
                "BOM ID": st.column_config.NumberColumn("BOM ID", width="small"),
                "子零件编码": st.column_config.TextColumn("子零件编码", width="medium"),
                "子零件名称": st.column_config.TextColumn("子零件名称", width="large"),
                "来源": st.column_config.TextColumn("来源", width="small"),
                "物料类型": st.column_config.TextColumn("物料类型", width="medium"),
                "用量": st.column_config.NumberColumn("用量", format="%.2f", width="small"),
                "损耗率": st.column_config.TextColumn("损耗率", width="small"),
                "生效日期": st.column_config.TextColumn("生效日期", width="small"),
            }
        )
    else:
        st.info("📭 当前无BOM项")

    st.markdown("---")

    # BOM操作区
    if boms:
        st.markdown("**🔧 BOM 操作**")

        # 选择BOM
        bom_options = {b.id: f"{b.child.part_code if b.child else '-'} - {b.child.name if b.child else ''} (用量:{b.quantity})" for b in boms if b}
        selected_id = st.selectbox(
            "选择要操作的BOM",
            options=list(bom_options.keys()),
            format_func=lambda x: bom_options.get(x, ""),
            key="bom_op_sel"
        )

        col1, col2 = st.columns(2)
        with col1:
            if st.button("✏️ 编辑", width="stretch"):
                st.session_state['edit_bom_id'] = selected_id
                st.rerun()
        with col2:
            if st.button("🗑️ 删除", type="primary", width="stretch"):
                if crud.delete_bom(selected_id):
                    st.session_state['bom_success_msg'] = "✅ BOM删除成功"
                else:
                    st.session_state['bom_error_msg'] = "❌ 删除失败"
                st.rerun()

        # 编辑弹窗
        if 'edit_bom_id' in st.session_state:
            edit_bom_id = st.session_state['edit_bom_id']
            with st.form(f"edit_bom_form_{edit_bom_id}"):
                st.markdown("### ✏️ 编辑BOM")
                bom = crud.get_bom_by_id(edit_bom_id)
                if bom:
                    child = bom.child
                    st.markdown(f"**子零件：** {child.part_code if child else '-'} - {child.name if child else '-'}")
                    col1, col2 = st.columns(2)
                    with col1:
                        new_quantity = st.number_input("用量", min_value=0.01, step=0.1, value=float(bom.quantity) if bom.quantity else 1.0)
                    with col2:
                        new_loss_rate = st.number_input("损耗率", min_value=0.0, max_value=1.0, step=0.01, value=float(bom.loss_rate) if bom.loss_rate else 0.0)

                    col1, col2 = st.columns(2)
                    with col1:
                        if st.form_submit_button("💾 保存修改", type="primary", width="stretch"):
                            try:
                                crud.update_bom(edit_bom_id, quantity=new_quantity, loss_rate=new_loss_rate)
                                st.session_state['bom_success_msg'] = "✅ BOM修改成功！"
                                st.session_state.pop('edit_bom_id', None)
                                st.rerun()
                            except Exception as e:
                                st.session_state['bom_error_msg'] = f"❌ 修改失败：{e}"
                                st.rerun()
                    with col2:
                        if st.form_submit_button("❌ 取消", width="stretch"):
                            st.session_state.pop('edit_bom_id', None)
                            st.rerun()

    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 1rem; color: #6c757d; font-size: 0.85rem;">
        <p style="margin: 0;">© 2026 零件成本管理系统 | BOM管理模块</p>
    </div>
    """, unsafe_allow_html=True)


def flatten_tree(tree):
    for node in tree:
        if node:
            yield node
            if node.get('children'):
                yield from flatten_tree(node['children'])


def get_max_level(tree, level=0):
    max_lvl = level
    for node in tree:
        if node and node.get('children'):
            child_lvl = get_max_level(node['children'], level + 1)
            max_lvl = max(max_lvl, child_lvl)
    return max_lvl
