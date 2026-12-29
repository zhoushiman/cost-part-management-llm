# pages/part_management.py
import streamlit as st
import crud
import pandas as pd
from database import Session, MaterialType, Unit, Currency


def show():
    st.markdown("""
    <style>
        .part-header {
            font-size: 1.8rem;
            font-weight: 700;
            color: #2E86AB;
            padding: 0.5rem 0;
            border-bottom: 2px solid #2E86AB;
            margin-bottom: 1.5rem;
        }
        .stButton>button {
            border-radius: 20px;
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<h1 class="part-header">🔩 零件主数据管理</h1>', unsafe_allow_html=True)

    if 'part_success_msg' in st.session_state:
        st.success(st.session_state['part_success_msg'])
        del st.session_state['part_success_msg']
    if 'part_error_msg' in st.session_state:
        st.error(st.session_state['part_error_msg'])
        del st.session_state['part_error_msg']

    # 统计指标
    st.markdown("**📊 数据概览**")

    all_parts_raw = crud.get_all_parts()
    all_parts = [p for p in all_parts_raw if p is not None]

    self_made_count = sum(1 for p in all_parts if p and p.is_self_made == 1)
    purchased_count = sum(1 for p in all_parts if p and p.is_self_made == 0)

    col1, col2, col3 = st.columns(3)
    col1.metric("📦 总零件数", len(all_parts))
    col2.metric("🏭 自制件", self_made_count)
    col3.metric("🛒 外购件", purchased_count)

    st.markdown("---")

    # 添加零件
    with st.expander("➕ 添加新零件", expanded=False):
        with st.form("add_part", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                part_code = st.text_input("零件编码 *", placeholder="如 PART-001")
                name = st.text_input("名称 *", placeholder="零件名称")
                description = st.text_area("描述", placeholder="可选描述信息")
            with col2:
                sess = Session()
                mt_choices = [(mt.id, mt.name) for mt in sess.query(MaterialType).all()]
                unit_choices = [(u.id, u.name) for u in sess.query(Unit).all()]
                curr_choices = [(c.id, f"{c.code} - {c.name}") for c in sess.query(Currency).all()]
                sess.close()

                material_type_id = st.selectbox(
                    "物料类型 *",
                    options=[c[0] for c in mt_choices] if mt_choices else [0],
                    format_func=lambda x: dict(mt_choices).get(x, "请先添加物料类型") if mt_choices else "请先添加物料类型"
                )
                unit_id = st.selectbox(
                    "单位 *",
                    options=[c[0] for c in unit_choices] if unit_choices else [0],
                    format_func=lambda x: dict(unit_choices).get(x, "请先添加单位") if unit_choices else "请先添加单位"
                )
                currency_id = st.selectbox(
                    "货币 *",
                    options=[c[0] for c in curr_choices] if curr_choices else [0],
                    format_func=lambda x: dict(curr_choices).get(x, "请先添加货币") if curr_choices else "请先添加货币"
                )

            # 零件类型
            st.markdown("**🏷️ 零件类型**")
            col1, col2 = st.columns(2)
            with col1:
                is_self_made = st.radio(
                    "来源",
                    options=[1, 0],
                    format_func=lambda x: "🏭 自制件" if x == 1 else "🛒 外购件",
                    horizontal=True,
                    index=0
                )
            with col2:
                part_type = st.selectbox(
                    "零件类型",
                    options=["PART", "SEMI", "PRODUCT"],
                    format_func=lambda x: {"PART": "🧩 零件", "SEMI": "🔧 半成品", "PRODUCT": "📦 成品"}.get(x, x),
                    index=0
                )

            # 成本字段
            st.markdown("**💰 成本信息**")
            col1, col2, col3 = st.columns(3)
            with col1:
                procurement_price = st.number_input("采购价", min_value=0.0, step=0.01, value=0.0)
            with col2:
                shipping_fee = st.number_input("运输费", min_value=0.0, step=0.01, value=0.0)
            with col3:
                unit_loss_rate = st.number_input("损耗率", min_value=0.0, max_value=1.0, step=0.01, value=0.0)

            col1, col2 = st.columns([1, 3])
            with col1:
                submitted = st.form_submit_button("✅ 添加零件", width="stretch")
            with col2:
                st.write("")

            if submitted:
                if not part_code or not name:
                    st.warning("⚠️ 零件编码和名称为必填项")
                else:
                    try:
                        crud.create_part(
                            part_code, name, description, material_type_id,
                            0.0, unit_id, currency_id,
                            is_self_made=is_self_made,
                            part_type=part_type,
                            procurement_price=procurement_price,
                            shipping_fee=shipping_fee,
                            unit_loss_rate=unit_loss_rate
                        )
                        st.session_state['part_success_msg'] = f"✅ 零件 {part_code} 添加成功！"
                        st.rerun()
                    except Exception as e:
                        st.session_state['part_error_msg'] = f"❌ 添加失败：{e}"
                        st.rerun()

    st.markdown("---")

    # 搜索与筛选
    st.markdown("**🔍 搜索与筛选**")

    col1, col2 = st.columns([3, 1])
    with col1:
        search_keyword = st.text_input(
            "关键词搜索",
            placeholder="输入零件编码或名称后按回车搜索...",
            label_visibility="collapsed",
            key="search_input"
        )
    with col2:
        per_page = st.selectbox("每页显示", options=[5, 10, 20, 50], index=1, label_visibility="collapsed")

    col1, col2 = st.columns(2)
    with col1:
        source_filter = st.selectbox(
            "来源筛选",
            options=[None, 1, 0],
            format_func=lambda x: "全部" if x is None else ("🏭 自制件" if x == 1 else "🛒 外购件")
        )
    with col2:
        type_filter = st.selectbox(
            "类型筛选",
            options=[None, "PART", "SEMI", "PRODUCT"],
            format_func=lambda x: "全部类型" if x is None else {"PART": "🧩 零件", "SEMI": "🔧 半成品", "PRODUCT": "📦 成品"}.get(x, x)
        )

    if st.button("🔍 搜索", width="stretch"):
        st.session_state.part_page = 1

    # 初始化分页
    if 'part_page' not in st.session_state:
        st.session_state.part_page = 1

    # 筛选
    items, total = crud.search_parts(
        keyword=search_keyword if search_keyword else None,
        page=st.session_state.part_page,
        per_page=per_page
    )
    items = [p for p in items if p is not None]

    # 过滤来源和类型
    if source_filter is not None:
        items = [p for p in items if p.is_self_made == source_filter]
    if type_filter is not None:
        items = [p for p in items if p.part_type == type_filter]

    # 零件列表
    if items:
        st.markdown("---")
        st.markdown(f"**📋 零件列表**（共 {total} 条结果）")

        data = []
        for p in items:
            source = "🏭 自制" if (p.is_self_made == 1) else "🛒 外购"
            ptype = {"PART": "零件", "SEMI": "半成品", "PRODUCT": "成品"}.get(p.part_type, p.part_type)
            
            # 获取成本数据
            cost = crud.get_cost_by_part(p.id)
            currency_code = p.currency.code if p.currency else "CNY"
            
            row = {
                "编码": p.part_code if p.part_code else "",
                "名称": p.name if p.name else "",
                "来源": source,
                "类型": ptype,
                "物料类型": p.material_type.name if p.material_type else "-",
                "单位": p.unit.code if p.unit else "-",
                "币种": currency_code,
            }
            
            if cost:
                if p.is_self_made == 0:
                    # 外购件
                    row["采购价"] = f"{cost.procurement_price:,.2f}" if cost.procurement_price else "0.00"
                    row["运输费"] = f"{cost.shipping_fee:,.2f}" if cost.shipping_fee else "0.00"
                    row["损耗率"] = f"{cost.unit_loss_rate*100:.1f}%" if cost.unit_loss_rate else "0.0%"
                    row["物料成本"] = "-"
                    row["人工成本"] = "-"
                    row["制造费用"] = "-"
                    row["其他费用"] = "-"
                else:
                    # 自制件
                    row["采购价"] = "-"
                    row["运输费"] = "-"
                    row["损耗率"] = "-"
                    row["物料成本"] = f"{cost.material_cost:,.2f}" if cost.material_cost else "0.00"
                    row["人工成本"] = f"{cost.labor_cost:,.2f}" if cost.labor_cost else "0.00"
                    row["制造费用"] = f"{cost.manufacturing_cost:,.2f}" if cost.manufacturing_cost else "0.00"
                    row["其他费用"] = f"{cost.other_cost:,.2f}" if cost.other_cost else "0.00"
                
                row["总成本"] = f"{cost.total_cost:,.2f}" if cost.total_cost else "0.00"
            else:
                row["采购价"] = "-"
                row["运输费"] = "-"
                row["损耗率"] = "-"
                row["物料成本"] = "-"
                row["人工成本"] = "-"
                row["制造费用"] = "-"
                row["其他费用"] = "-"
                row["总成本"] = "未计算"
            
            data.append(row)
        df = pd.DataFrame(data)

        column_config = {
            "编码": st.column_config.TextColumn("编码", width="medium"),
            "名称": st.column_config.TextColumn("名称", width="large"),
            "来源": st.column_config.TextColumn("来源", width="small"),
            "类型": st.column_config.TextColumn("类型", width="small"),
            "物料类型": st.column_config.TextColumn("物料类型", width="medium"),
            "单位": st.column_config.TextColumn("单位", width="small"),
            "币种": st.column_config.TextColumn("币种", width="small"),
            "采购价": st.column_config.TextColumn("采购价", width="medium"),
            "运输费": st.column_config.TextColumn("运输费", width="medium"),
            "损耗率": st.column_config.TextColumn("损耗率", width="small"),
            "物料成本": st.column_config.TextColumn("物料成本", width="medium"),
            "人工成本": st.column_config.TextColumn("人工成本", width="medium"),
            "制造费用": st.column_config.TextColumn("制造费用", width="medium"),
            "其他费用": st.column_config.TextColumn("其他费用", width="medium"),
            "总成本": st.column_config.TextColumn("总成本", width="medium"),
        }

        st.dataframe(
            df,
            width="stretch",
            hide_index=True,
            height=350,
            column_config=column_config
        )

        # 操作按钮区
        st.markdown("---")
        st.markdown("**🔧 零件操作**")

        all_parts_clean = [p for p in all_parts if p is not None]
        part_options = {p.part_code: p.id for p in all_parts_clean if p.part_code}

        if not part_options:
            st.warning("⚠️ 没有可操作的零件")
        else:
            sel_code = st.selectbox("选择零件", options=list(part_options.keys()), key="op_part_sel")

            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("✏️ 编辑零件", width="stretch"):
                    st.session_state['edit_part_code'] = sel_code
                    st.rerun()
            with c2:
                if st.button("🗑️ 删除零件", type="primary", width="stretch"):
                    st.session_state['delete_confirm_id'] = part_options.get(sel_code)
                    st.session_state['delete_confirm_code'] = sel_code
                    st.rerun()
            with c3:
                if st.button("📦 跳转BOM", width="stretch"):
                    target_id = part_options.get(sel_code)
                    if target_id:
                        st.session_state['selected_part_id_for_bom'] = target_id
                        st.session_state['current_page'] = 'bom'
                        st.rerun()

            # 删除确认弹窗
            if 'delete_confirm_code' in st.session_state:
                st.markdown("---")
                st.error(f"确定要删除零件 {st.session_state['delete_confirm_code']} 吗？")
                st.caption("⚠️ 此操作不可恢复，且该零件可能被BOM引用！")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("✅ 确认删除", type="primary"):
                        if crud.delete_part(st.session_state['delete_confirm_id']):
                            st.session_state['part_success_msg'] = "✅ 零件删除成功"
                        else:
                            st.session_state['part_error_msg'] = "❌ 删除失败，该零件可能被BOM引用"
                        for key in ['delete_confirm_id', 'delete_confirm_code']:
                            if key in st.session_state:
                                del st.session_state[key]
                        st.rerun()
                with c2:
                    if st.button("❌ 取消"):
                        for key in ['delete_confirm_id', 'delete_confirm_code']:
                            if key in st.session_state:
                                del st.session_state[key]
                        st.rerun()

            # 编辑弹窗
            if 'edit_part_code' in st.session_state:
                st.markdown("---")
                st.markdown("### ✏️ 编辑零件")
                target = crud.get_part_by_code(st.session_state.get('edit_part_code'))

                if target and target.id:
                    col1, col2 = st.columns(2)
                    with col1:
                        new_code = st.text_input("零件编码 *", value=target.part_code if target.part_code else "")
                        new_name = st.text_input("名称 *", value=target.name if target.name else "")
                        new_desc = st.text_area("描述", value=target.description or "" if target.description else "")
                    with col2:
                        sess = Session()
                        mt_choices = [(mt.id, mt.name) for mt in sess.query(MaterialType).all()]
                        unit_choices = [(u.id, u.name) for u in sess.query(Unit).all()]
                        curr_choices = [(c.id, f"{c.code} - {c.name}") for c in sess.query(Currency).all()]
                        sess.close()

                        mt_ids = [c[0] for c in mt_choices]
                        curr_mt_idx = mt_ids.index(target.material_type_id) if target.material_type_id and target.material_type_id in mt_ids else 0
                        new_mt = st.selectbox("物料类型", options=mt_ids if mt_choices else [0],
                            format_func=lambda x: dict(mt_choices).get(x, "") if mt_choices else "", index=curr_mt_idx)

                        unit_ids = [c[0] for c in unit_choices]
                        curr_unit_idx = unit_ids.index(target.unit_id) if target.unit_id and target.unit_id in unit_ids else 0
                        new_unit = st.selectbox("单位", options=unit_ids if unit_choices else [0],
                            format_func=lambda x: dict(unit_choices).get(x, "") if unit_choices else "", index=curr_unit_idx)

                        curr_ids = [c[0] for c in curr_choices]
                        curr_curr_idx = curr_ids.index(target.currency_id) if target.currency_id and target.currency_id in curr_ids else 0
                        new_curr = st.selectbox("货币", options=curr_ids if curr_choices else [0],
                            format_func=lambda x: dict(curr_choices).get(x, "") if curr_choices else "", index=curr_curr_idx)

                    # 零件类型
                    st.markdown("**🏷️ 零件类型**")
                    col1, col2 = st.columns(2)
                    with col1:
                        new_self_made = st.radio(
                            "来源",
                            options=[1, 0],
                            format_func=lambda x: "🏭 自制件" if x == 1 else "🛒 外购件",
                            horizontal=True,
                            index=target.is_self_made if target.is_self_made in [0, 1] else 0
                        )
                    with col2:
                        type_options = ["PART", "SEMI", "PRODUCT"]
                        type_labels = {"PART": "🧩 零件", "SEMI": "🔧 半成品", "PRODUCT": "📦 成品"}
                        curr_type_idx = type_options.index(target.part_type) if target.part_type in type_options else 0
                        new_part_type = st.selectbox(
                            "零件类型",
                            options=type_options,
                            format_func=lambda x: type_labels.get(x, x),
                            index=curr_type_idx
                        )

                    # 成本字段
                    st.markdown("**💰 成本信息**")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        new_procurement = st.number_input("采购价", value=float(target.procurement_price) if target.procurement_price else 0.0)
                    with col2:
                        new_shipping = st.number_input("运输费", value=float(target.shipping_fee) if target.shipping_fee else 0.0)
                    with col3:
                        new_loss = st.number_input("损耗率", value=float(target.unit_loss_rate) if target.unit_loss_rate else 0.0, max_value=1.0)

                    c1, c2, c3 = st.columns([1, 1, 2])
                    with c1:
                        if st.button("💾 保存修改", type="primary"):
                            try:
                                crud.update_part(
                                    target.id,
                                    part_code=new_code,
                                    name=new_name,
                                    description=new_desc,
                                    material_type_id=new_mt,
                                    weight=target.weight or 0.0,
                                    unit_id=new_unit,
                                    currency_id=new_curr,
                                    is_self_made=new_self_made,
                                    part_type=new_part_type,
                                    procurement_price=new_procurement,
                                    shipping_fee=new_shipping,
                                    unit_loss_rate=new_loss
                                )
                                st.session_state['part_success_msg'] = "✅ 零件修改成功！"
                                for key in ['edit_part_code', 'edit_part_id']:
                                    if key in st.session_state:
                                        del st.session_state[key]
                                st.rerun()
                            except Exception as e:
                                st.session_state['part_error_msg'] = f"❌ 修改失败：{e}"
                                st.rerun()
                    with c2:
                        if st.button("❌ 取消"):
                            for key in ['edit_part_code', 'edit_part_id']:
                                if key in st.session_state:
                                    del st.session_state[key]
                            st.rerun()
                else:
                    st.error("❌ 未找到该零件")
                    for key in ['edit_part_code', 'edit_part_id']:
                        if key in st.session_state:
                            del st.session_state[key]

        # 分页
        st.markdown("---")
        total_pages = (total + per_page - 1) // per_page if total > 0 else 1
        current_page = st.session_state.part_page

        col1, col2, col3, col4, col5 = st.columns([1, 1, 2, 1, 1])

        with col1:
            if st.button("⏮️", disabled=(current_page <= 1), width="stretch"):
                st.session_state.part_page = 1
                st.rerun()
        with col2:
            if st.button("◀", disabled=(current_page <= 1), width="stretch"):
                st.session_state.part_page -= 1
                st.rerun()

        with col3:
            col_j1, col_j2, col_j3 = st.columns([1, 1, 1])
            with col_j1:
                jump_to = st.number_input("", min_value=1, max_value=total_pages, value=current_page, step=1, label_visibility="collapsed", key="jump_page_input")
            with col_j2:
                st.write("")
                if st.button("跳转", width="stretch", key="jump_btn"):
                    st.session_state.part_page = jump_to
                    st.rerun()
            with col_j3:
                st.markdown(f"<div style='padding: 0.5rem; text-align: center; color: #6c757d;'>第 {current_page}/{total_pages} 页<br>共 {total} 条</div>", unsafe_allow_html=True)

        with col4:
            if st.button("▶", disabled=(current_page >= total_pages), width="stretch"):
                st.session_state.part_page += 1
                st.rerun()
        with col5:
            if st.button("⏭️", disabled=(current_page >= total_pages), width="stretch"):
                st.session_state.part_page = total_pages
                st.rerun()

    else:
        st.info("📭 没有符合条件的零件，请添加或调整搜索条件")

    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 1rem; color: #6c757d; font-size: 0.85rem;">
        <p style="margin: 0;">© 2026 零件成本管理系统 | 零件管理模块</p>
    </div>
    """, unsafe_allow_html=True)
