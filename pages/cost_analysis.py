# pages/cost_analysis.py
import streamlit as st
import crud
import pandas as pd
import plotly.express as px
from cost_calculation import calculate_part_unit_cost, calculate_product_cost
from database import Session, Part, BOM


def render_cost_tree(tree, level=0):
    """渲染成本计算的结构树"""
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

        quantity = node.get('quantity', 1)
        loss_rate = node.get('loss_rate', 0)

        # 获取子件成本
        child_cost = crud.get_cost_by_part(part.id)
        if child_cost and child_cost.total_cost:
            unit_cost = child_cost.total_cost
        elif part.procurement_price:
            unit_cost = part.procurement_price + (part.procurement_price * (part.unit_loss_rate or 0))
        else:
            unit_cost = part.default_cost or 0

        line_cost = unit_cost * quantity * (1 + loss_rate)

        # 缩进
        indent = "    " * level + ("└─ " if is_last_child else "├─ ")

        # 显示行
        cols = st.columns([5, 1, 1, 1])
        with cols[0]:
            st.markdown(f"""
            <div style="
                background: {"linear-gradient(135deg, " + level_color + "11 0%, white 100%)" if level == 0 else "white"};
                border: 1px solid #e9ecef;
                padding: 0.6rem 1rem;
                margin: 0.2rem 0;
                border-radius: 6px;
                {'border-left: 3px solid ' + level_color if level == 0 else ''}
            ">
                <span style="color: #6c757d; font-family: monospace;">{indent}</span>
                <span style="font-weight: 600; color: {level_color};">{type_icon} {part.part_code}</span>
                <span style="color: #495057;"> - {part.name}</span>
                <span style="margin-left: 0.5rem; font-size: 0.85rem;">{source_icon}</span>
            </div>
            """, unsafe_allow_html=True)
        with cols[1]:
            st.caption(f"×{quantity}")
        with cols[2]:
            st.caption(f"¥{unit_cost:.2f}")
        with cols[3]:
            st.caption(f"¥{line_cost:,.2f}")

        children = node.get('children')
        if children:
            render_cost_tree(children, level + 1)


def show():
    st.markdown("""
    <style>
        .cost-header {
            font-size: 1.8rem;
            font-weight: 700;
            color: #2E86AB;
            padding: 0.5rem 0;
            border-bottom: 2px solid #2E86AB;
            margin-bottom: 1.5rem;
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<h1 class="cost-header">💰 成本计算</h1>', unsafe_allow_html=True)

    all_parts = crud.get_all_parts()
    all_parts = [p for p in all_parts if p is not None]

    if not all_parts:
        st.info("📭 暂无零件，请先在零件管理中添加零件")
        return

    # 选择零件
    part_options = {p.id: f"{p.part_code} - {p.name}" for p in all_parts if p and p.part_code}
    selected_id = st.selectbox(
        "选择零件",
        options=list(part_options.keys()),
        format_func=lambda x: part_options[x]
    )

    if selected_id:
        cost = crud.get_cost_by_part(selected_id)
        part = crud.get_part_by_id(selected_id)

        with Session() as sess:
            has_bom = sess.query(BOM).filter_by(parent_part_id=part.id).first()
            is_parent = has_bom is not None

        source = "🏭 自制" if (part.is_self_made == 1) else "🛒 外购"
        type_name = {"PART": "零件", "SEMI": "半成品", "PRODUCT": "成品"}.get(part.part_type, part.part_type)

        st.markdown(f"### 📦 {part.part_code} - {part.name} <span style='color: #6c757d;'>({source} | {type_name})</span>", unsafe_allow_html=True)
        st.markdown("")  # 空行

        # 费用参数输入
        st.markdown("**💰 费用参数**")
        col1, col2 = st.columns(2)
        with col1:
            labor_cost = st.number_input(
                "人工费用",
                min_value=0.0, step=1.0,
                value=float(cost.labor_cost if cost and cost.labor_cost else 0),
                key="labor_cost_input"
            )
            manufacturing_cost = st.number_input(
                "制造费用",
                min_value=0.0, step=1.0,
                value=float(cost.manufacturing_cost if cost and cost.manufacturing_cost else 0),
                key="manufacturing_cost_input"
            )
        with col2:
            other_cost = st.number_input(
                "其他费用",
                min_value=0.0, step=1.0,
                value=float(cost.other_cost if cost and cost.other_cost else 0),
                key="other_cost_input"
            )
            other_remark = st.text_input(
                "备注",
                value=cost.other_remark if cost and cost.other_remark else "",
                placeholder="其他费用说明",
                key="other_remark_input"
            )

        if st.button("🔄 计算成本", type="primary", width="stretch"):
            try:
                with st.spinner("计算中..."):
                    if is_parent:
                        result = calculate_product_cost(selected_id, labor_cost=labor_cost,
                                              manufacturing_cost=manufacturing_cost,
                                              other_cost=other_cost,
                                              other_remark=other_remark)
                    else:
                        result = calculate_part_unit_cost(selected_id, manufacturing_cost=manufacturing_cost)
                if result is not None:
                    st.session_state['cost_calc_success'] = f"✅ 成本计算成功！总成本：¥{result:,.2f}"
                else:
                    st.session_state['cost_calc_error'] = "❌ 成本计算失败，未找到零件数据"
            except Exception as e:
                st.session_state['cost_calc_error'] = f"❌ 成本计算失败：{e}"
            st.rerun()

        if 'cost_calc_success' in st.session_state:
            st.success(st.session_state['cost_calc_success'])
            del st.session_state['cost_calc_success']
        if 'cost_calc_error' in st.session_state:
            st.error(st.session_state['cost_calc_error'])
            del st.session_state['cost_calc_error']

        # 成本指标
        st.markdown("---")
        st.markdown("**📊 成本明细**")

        if cost is None:
            st.info("💡 点击「计算成本」按钮获取成本数据")
        else:
            col1, col2, col3, col4 = st.columns(4)
            if is_parent:
                col1.metric("💎 物料成本", f"¥{cost.material_cost or 0:,.2f}")
                col2.metric("👷 人工", f"¥{cost.labor_cost or 0:,.2f}")
                col3.metric("⚙️ 制造", f"¥{cost.manufacturing_cost or 0:,.2f}")
                col4.metric("💰 总成本", f"¥{cost.total_cost or 0:,.2f}")
            else:
                col1.metric("🛒 采购价", f"¥{cost.procurement_price or 0:.2f}")
                col2.metric("🚚 运输费", f"¥{cost.shipping_fee or 0:.2f}")
                col3.metric("⚙️ 损耗", f"¥{(cost.procurement_price or 0) * (cost.unit_loss_rate or 0):.2f}")
                col4.metric("💰 总成本", f"¥{cost.total_cost or 0:.2f}")

        st.markdown("---")

        # 如果有BOM，显示结构树
        if cost is not None:
            if is_parent:
                st.markdown("**🌳 BOM 展开结构**")

                tree = crud.get_bom_tree(part.id)
                if tree:
                    # 表头
                    col1, col2, col3, col4 = st.columns([5, 1, 1, 1])
                    with col1:
                        st.markdown("**零件**")
                    with col2:
                        st.markdown("**用量**")
                    with col3:
                        st.markdown("**单价**")
                    with col4:
                        st.markdown("**行成本**")

                    render_cost_tree(tree)

                    st.markdown("---")

                    # 成本构成图
                    st.markdown("**📈 成本构成**")

                    col1, col2 = st.columns(2)
                    with col1:
                        labor = cost.labor_cost or 0
                        mfg = cost.manufacturing_cost or 0
                        other = cost.other_cost or 0
                        total = cost.total_cost or 0

                        if total > 0:
                            fig_pie = px.pie(
                                names=["物料成本", "人工", "制造费用", "其他费用"],
                                values=[cost.material_cost or 0, labor, mfg, other],
                                title="成本构成比例",
                                color_discrete_sequence=["#2E86AB", "#17a2b8", "#6c757d", "#f8d7da"],
                                hole=0.4,
                            )
                            fig_pie.update_traces(textposition="inside", textinfo="percent+label")
                            fig_pie.update_layout(paper_bgcolor="white")
                            st.plotly_chart(fig_pie, width="stretch")
                    with col2:
                        cost_breakdown = pd.DataFrame({
                            '成本项': ['物料成本', '人工', '制造费用', '其他费用'],
                            '金额': [cost.material_cost or 0, cost.labor_cost or 0,
                                    cost.manufacturing_cost or 0, cost.other_cost or 0]
                        })
                        fig_bar = px.bar(
                            cost_breakdown,
                            x='成本项',
                            y='金额',
                            color='成本项',
                            text=[f"¥{p:,.2f}" for p in cost_breakdown['金额']],
                            color_discrete_map={"物料成本": "#2E86AB", "人工": "#17a2b8",
                                              "制造费用": "#6c757d", "其他费用": "#f8d7da"},
                            title="成本明细"
                        )
                        fig_bar.update_layout(plot_bgcolor="white", paper_bgcolor="white", showlegend=False)
                        fig_bar.update_traces(textposition="outside")
                        st.plotly_chart(fig_bar, width="stretch")
                else:
                    st.info("该零件无BOM子件")
            else:
                # 终端零件成本构成
                st.markdown("**📈 成本构成**")

                col1, col2 = st.columns(2)
                with col1:
                    proc = cost.procurement_price or 0
                    ship = cost.shipping_fee or 0
                    loss = proc * (cost.unit_loss_rate or 0)
                    mfg = cost.manufacturing_cost or 0

                    total = proc + ship + loss + mfg
                    if total > 0:
                        fig_pie = px.pie(
                            names=["采购价", "运输费", "损耗", "制造费用"],
                            values=[proc, ship, loss, mfg],
                            title="成本构成比例",
                            color_discrete_sequence=["#2E86AB", "#48a4d4", "#f8d7da", "#17a2b8"],
                            hole=0.4,
                        )
                        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
                        fig_pie.update_layout(paper_bgcolor="white")
                        st.plotly_chart(fig_pie, width="stretch")
                with col2:
                    cost_breakdown = pd.DataFrame({
                        '成本项': ['采购价', '运输费', '损耗', '制造费用'],
                        '金额': [proc, ship, loss, mfg]
                    })
                    fig_bar = px.bar(
                        cost_breakdown,
                        x='成本项',
                        y='金额',
                        color='成本项',
                        text=[f"¥{p:,.2f}" for p in cost_breakdown['金额']],
                        color_discrete_map={"采购价": "#2E86AB", "运输费": "#48a4d4",
                                          "损耗": "#f8d7da", "制造费用": "#17a2b8"},
                        title="成本明细"
                    )
                    fig_bar.update_layout(plot_bgcolor="white", paper_bgcolor="white", showlegend=False)
                    fig_bar.update_traces(textposition="outside")
                    st.plotly_chart(fig_bar, width="stretch")

    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 1rem; color: #6c757d; font-size: 0.85rem;">
        <p style="margin: 0;">© 2026 零件成本管理系统 | 成本计算模块</p>
    </div>
    """, unsafe_allow_html=True)
