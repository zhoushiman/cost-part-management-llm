# pages/config_management.py
import streamlit as st
import crud
import pandas as pd
from database import Session


# 初始化默认配置数据
def init_default_config():
    """初始化默认配置数据"""
    try:
        # 货币
        currencies = crud.get_all_currencies()
        if not currencies:
            crud.create_currency("CNY", "人民币", "¥", "中国法定货币")
            crud.create_currency("USD", "美元", "$", "美国法定货币")
            crud.create_currency("EUR", "欧元", "€", "欧盟法定货币")
            crud.create_currency("JPY", "日元", "¥", "日本法定货币")
            crud.create_currency("GBP", "英镑", "£", "英国法定货币")

        # 单位
        units = crud.get_all_units()
        if not units:
            crud.create_unit("kg", "千克", "重量单位")
            crud.create_unit("g", "克", "重量单位")
            crud.create_unit("m", "米", "长度单位")
            crud.create_unit("cm", "厘米", "长度单位")
            crud.create_unit("mm", "毫米", "长度单位")
            crud.create_unit("pcs", "件", "数量单位")
            crud.create_unit("box", "盒", "包装单位")
            crud.create_unit("set", "套", "套装单位")

        # 物料类型
        mts = crud.get_all_material_types()
        if not mts:
            crud.create_material_type("METAL", "金属材料", "各类金属原材料")
            crud.create_material_type("PLASTIC", "塑料材料", "塑料粒子或成型件")
            crud.create_material_type("ELECTRONIC", "电子元器件", "电阻、电容、IC等")
            crud.create_material_type("MECHANICAL", "机械零件", "齿轮、轴承等")
            crud.create_material_type("SURFACE", "表面处理", "涂料、电镀等")
            crud.create_material_type("PACKAGING", "包装材料", "纸箱、泡沫等")
            crud.create_material_type("FASTENER", "紧固件", "螺丝、螺母等")
            crud.create_material_type("OTHER", "其他材料", "其他类材料")

        # 区域
        regions = crud.get_all_regions()
        if not regions:
            crud.create_region("CN", "中国", "中国大陆地区")
            crud.create_region("US", "美国", "北美地区")
            crud.create_region("EU", "欧盟", "欧洲联盟地区")
            crud.create_region("JP", "日本", "日本地区")
            crud.create_region("KR", "韩国", "韩国地区")
            crud.create_region("TW", "台湾", "台湾地区")
            crud.create_region("HK", "香港", "香港特别行政区")

        return True
    except Exception as e:
        return False


def parse_uploaded_file(uploaded_file):
    try:
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        elif uploaded_file.name.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(uploaded_file)
        else:
            return None, "不支持的文件格式，请上传CSV或Excel文件"
        return df, None
    except Exception as e:
        return None, f"文件解析失败：{e}"


def import_config_data(df, config_type):
    success_count = 0
    fail_count = 0
    errors = []

    column_mappings = {
        'currency': {
            'code': ['code', '编码', '代码', '货币代码', 'currency_code'],
            'name': ['name', '名称', '货币名称', 'currency_name'],
            'symbol': ['symbol', '符号', '货币符号', 'currency_symbol'],
            'description': ['description', '描述', '说明', '备注', 'desc']
        },
        'unit': {
            'code': ['code', '编码', '代码', '单位代码', 'unit_code'],
            'name': ['name', '名称', '单位名称', 'unit_name'],
            'description': ['description', '描述', '说明', '备注', 'desc']
        },
        'material_type': {
            'code': ['code', '编码', '代码', '类型代码', 'material_type_code'],
            'name': ['name', '名称', '类型名称', 'material_type_name'],
            'description': ['description', '描述', '说明', '备注', 'desc']
        },
        'region': {
            'code': ['code', '编码', '代码', '区域代码', 'region_code'],
            'name': ['name', '名称', '区域名称', 'region_name'],
            'description': ['description', '描述', '说明', '备注', 'desc']
        }
    }

    mapping = column_mappings.get(config_type, {})

    def find_column(df, possible_names):
        for col in df.columns:
            col_lower = str(col).strip().lower()
            for name in possible_names:
                if name.lower() == col_lower:
                    return col
        return None

    col_map = {}
    for field, possible_names in mapping.items():
        col = find_column(df, possible_names)
        if col:
            col_map[field] = col

    required_fields = ['code', 'name']
    missing_required = [f for f in required_fields if f not in col_map]
    if missing_required:
        return 0, len(df), [f"缺少必填列：{', '.join(missing_required)}。请确保文件包含 code/编码 和 name/名称 列"]

    for idx, row in df.iterrows():
        try:
            code = str(row[col_map['code']]).strip() if pd.notna(row[col_map['code']]) else ''
            name = str(row[col_map['name']]).strip() if pd.notna(row[col_map['name']]) else ''

            if not code or not name:
                fail_count += 1
                errors.append(f"第{idx+2}行：编码或名称为空")
                continue

            description = ''
            if 'description' in col_map:
                desc_val = row[col_map['description']]
                if pd.notna(desc_val):
                    description = str(desc_val).strip()

            symbol = ''
            if config_type == 'currency' and 'symbol' in col_map:
                sym_val = row[col_map['symbol']]
                if pd.notna(sym_val):
                    symbol = str(sym_val).strip()

            if config_type == 'currency':
                crud.create_currency(code.upper(), name, symbol, description)
            elif config_type == 'unit':
                crud.create_unit(code, name, description)
            elif config_type == 'material_type':
                crud.create_material_type(code.upper(), name, description)
            elif config_type == 'region':
                crud.create_region(code.upper(), name, description)

            success_count += 1
        except Exception as e:
            fail_count += 1
            errors.append(f"第{idx+2}行：{str(e)}")

    return success_count, fail_count, errors


def show():
    init_default_config()

    st.markdown("""
    <style>
        .config-header {
            font-size: 1.8rem;
            font-weight: 700;
            color: #2E86AB;
            padding: 0.5rem 0;
            border-bottom: 2px solid #2E86AB;
            margin-bottom: 1.5rem;
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<h1 class="config-header">⚙️ 基础配置数据管理</h1>', unsafe_allow_html=True)

    if 'config_success_msg' in st.session_state:
        st.success(st.session_state['config_success_msg'])
        del st.session_state['config_success_msg']
    if 'config_error_msg' in st.session_state:
        st.error(st.session_state['config_error_msg'])
        del st.session_state['config_error_msg']
    if 'config_error_details' in st.session_state:
        with st.expander("📋 查看错误详情"):
            for err in st.session_state['config_error_details']:
                st.write(f"- {err}")
        del st.session_state['config_error_details']

    st.info("💡 系统已自动导入常用配置。支持添加、编辑、删除操作。")

    tab1, tab2, tab3, tab4 = st.tabs([
        "💰 货币管理",
        "⚖️ 单位管理",
        "🧩 物料类型",
        "🌍 区域管理"
    ])

    # ========== 货币管理 ==========
    with tab1:
        if 'add_currency_expanded' not in st.session_state:
            st.session_state['add_currency_expanded'] = False

        # 添加货币
        with st.expander("➕ 添加新货币", expanded=st.session_state['add_currency_expanded']):
            with st.form("add_currency_form"):
                col1, col2 = st.columns(2)
                with col1:
                    code = st.text_input("货币代码 *", placeholder="如 CNY", max_chars=3)
                    name = st.text_input("货币名称 *", placeholder="如 人民币")
                with col2:
                    symbol = st.text_input("货币符号", placeholder="如 ¥")
                    desc = st.text_input("描述", placeholder="可选描述信息")

                st.caption("💡 提示：带 * 号的字段为必填项")

                col1, col2 = st.columns([1, 1])
                with col1:
                    submitted = st.form_submit_button("✅ 确认添加", width="stretch", type="primary")
                with col2:
                    cancel_submit = st.form_submit_button("❌ 取消", width="stretch")

                if cancel_submit:
                    st.session_state['add_currency_expanded'] = False
                    st.rerun()

                if submitted:
                    if code and name:
                        try:
                            crud.create_currency(code.upper(), name, symbol, desc)
                            st.session_state['config_success_msg'] = f"✅ 货币 {code} 添加成功！"
                            st.session_state['add_currency_expanded'] = False
                            st.rerun()
                        except Exception as e:
                            st.session_state['config_error_msg'] = f"❌ 添加失败：{e}"
                            st.rerun()
                    else:
                        st.warning("⚠️ 代码和名称为必填项")

        # 导入货币
        if 'import_currency_expanded' not in st.session_state:
            st.session_state['import_currency_expanded'] = False

        with st.expander("📤 批量导入货币", expanded=st.session_state['import_currency_expanded']):
            st.info("💡 支持CSV和Excel文件。必填列：code/编码、name/名称；可选列：symbol/符号、description/描述/备注")
            uploaded_file = st.file_uploader("选择文件", type=['csv', 'xlsx', 'xls'], key="currency_upload")
            if uploaded_file:
                df, error = parse_uploaded_file(uploaded_file)
                if error:
                    st.error(error)
                else:
                    st.write(f"📋 预览（共 {len(df)} 条数据）：")
                    st.dataframe(df.head(5), width="stretch")
                    col1, col2 = st.columns([1, 3])
                    with col1:
                        if st.button("🚀 开始导入", type="primary", width="stretch", key="do_import_currency"):
                            with st.spinner("导入中..."):
                                success, fail, errors = import_config_data(df, 'currency')
                            if success > 0:
                                st.session_state['config_success_msg'] = f"✅ 导入完成：成功 {success} 条，失败 {fail} 条"
                            else:
                                st.session_state['config_error_msg'] = f"❌ 导入失败：{fail} 条数据有误"
                            if errors:
                                st.session_state['config_error_details'] = errors
                            st.session_state['import_currency_expanded'] = False
                            st.rerun()

        currencies = crud.get_all_currencies()
        if currencies:
            st.markdown("**📋 货币列表**")
            data = []
            for c in currencies:
                if c:
                    data.append({
                        "代码": c.code or "",
                        "名称": c.name or "",
                        "符号": c.symbol or "-",
                        "描述": c.description or "-"
                    })
            df = pd.DataFrame(data)

            st.dataframe(df, width="stretch", hide_index=True, height=300)

            st.markdown("---")
            st.markdown("**🔧 操作**")
            curr_options = {c.id: f"{c.code} - {c.name}" for c in currencies if c and c.code}
            selected_id = st.selectbox("选择要操作的货币", options=list(curr_options.keys()), format_func=lambda x: curr_options.get(x, ""), key="curr_op_sel")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("✏️ 编辑", width="stretch", key="edit_curr"):
                    st.session_state['edit_currency_id'] = selected_id
                    st.rerun()
            with col2:
                if st.button("🗑️ 删除", type="primary", width="stretch", key="del_curr"):
                    if crud.delete_currency(selected_id):
                        st.session_state['config_success_msg'] = "✅ 货币删除成功"
                    else:
                        st.session_state['config_error_msg'] = "❌ 删除失败"
                    st.rerun()

            # 编辑弹窗
            if 'edit_currency_id' in st.session_state:
                st.markdown("---")
                with st.form("edit_currency_form"):
                    st.markdown("### ✏️ 编辑货币")
                    curr = crud.get_currency_by_id(st.session_state['edit_currency_id'])
                    if curr:
                        col1, col2 = st.columns(2)
                        with col1:
                            new_code = st.text_input("货币代码", value=curr.code or "")
                            new_name = st.text_input("货币名称", value=curr.name or "")
                        with col2:
                            new_symbol = st.text_input("货币符号", value=curr.symbol or "")
                            new_desc = st.text_input("描述", value=curr.description or "")

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.form_submit_button("💾 保存", type="primary", width="stretch"):
                                try:
                                    crud.update_currency(curr.id, new_code, new_name, new_symbol, new_desc)
                                    st.session_state['config_success_msg'] = "✅ 货币修改成功！"
                                    st.session_state.pop('edit_currency_id', None)
                                    st.rerun()
                                except Exception as e:
                                    st.session_state['config_error_msg'] = f"❌ 修改失败：{e}"
                                    st.rerun()
                        with col2:
                            if st.form_submit_button("❌ 取消", width="stretch"):
                                st.session_state.pop('edit_currency_id', None)
                                st.rerun()
        else:
            st.info("📭 暂无货币数据")

    # ========== 单位管理 ==========
    with tab2:
        if 'add_unit_expanded' not in st.session_state:
            st.session_state['add_unit_expanded'] = False

        with st.expander("➕ 添加新单位", expanded=st.session_state['add_unit_expanded']):
            with st.form("add_unit_form"):
                col1, col2 = st.columns(2)
                with col1:
                    code = st.text_input("单位代码 *", placeholder="如 kg")
                    name = st.text_input("单位名称 *", placeholder="如 千克")
                with col2:
                    desc = st.text_area("描述", placeholder="可选描述信息")

                st.caption("💡 提示：带 * 号的字段为必填项")

                col1, col2 = st.columns([1, 1])
                with col1:
                    submitted = st.form_submit_button("✅ 确认添加", width="stretch", type="primary")
                with col2:
                    cancel_submit = st.form_submit_button("❌ 取消", width="stretch")

                if cancel_submit:
                    st.session_state['add_unit_expanded'] = False
                    st.rerun()

                if submitted:
                    if code and name:
                        try:
                            crud.create_unit(code, name, desc)
                            st.session_state['config_success_msg'] = f"✅ 单位 {code} 添加成功！"
                            st.session_state['add_unit_expanded'] = False
                            st.rerun()
                        except Exception as e:
                            st.session_state['config_error_msg'] = f"❌ 添加失败：{e}"
                            st.rerun()
                    else:
                        st.warning("⚠️ 代码和名称为必填项")

        # 导入单位
        if 'import_unit_expanded' not in st.session_state:
            st.session_state['import_unit_expanded'] = False

        with st.expander("📤 批量导入单位", expanded=st.session_state['import_unit_expanded']):
            st.info("💡 支持CSV和Excel文件。必填列：code/编码、name/名称；可选列：description/描述/备注")
            uploaded_file = st.file_uploader("选择文件", type=['csv', 'xlsx', 'xls'], key="unit_upload")
            if uploaded_file:
                df, error = parse_uploaded_file(uploaded_file)
                if error:
                    st.error(error)
                else:
                    st.write(f"📋 预览（共 {len(df)} 条数据）：")
                    st.dataframe(df.head(5), width="stretch")
                    col1, col2 = st.columns([1, 3])
                    with col1:
                        if st.button("🚀 开始导入", type="primary", width="stretch", key="do_import_unit"):
                            with st.spinner("导入中..."):
                                success, fail, errors = import_config_data(df, 'unit')
                            if success > 0:
                                st.session_state['config_success_msg'] = f"✅ 导入完成：成功 {success} 条，失败 {fail} 条"
                            else:
                                st.session_state['config_error_msg'] = f"❌ 导入失败：{fail} 条数据有误"
                            if errors:
                                st.session_state['config_error_details'] = errors
                            st.session_state['import_unit_expanded'] = False
                            st.rerun()

        units = crud.get_all_units()
        if units:
            st.markdown("**📋 单位列表**")
            data = []
            for u in units:
                if u:
                    data.append({
                        "代码": u.code or "",
                        "名称": u.name or "",
                        "描述": u.description or "-"
                    })
            df = pd.DataFrame(data)

            st.dataframe(df, width="stretch", hide_index=True, height=300)

            st.markdown("---")
            st.markdown("**🔧 操作**")
            unit_options = {u.id: f"{u.code} - {u.name}" for u in units if u and u.code}
            selected_id = st.selectbox("选择要操作的单位", options=list(unit_options.keys()), format_func=lambda x: unit_options.get(x, ""), key="unit_op_sel")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("✏️ 编辑", width="stretch", key="edit_unit"):
                    st.session_state['edit_unit_id'] = selected_id
                    st.rerun()
            with col2:
                if st.button("🗑️ 删除", type="primary", width="stretch", key="del_unit"):
                    if crud.delete_unit(selected_id):
                        st.session_state['config_success_msg'] = "✅ 单位删除成功"
                    else:
                        st.session_state['config_error_msg'] = "❌ 删除失败"
                    st.rerun()

            # 编辑弹窗
            if 'edit_unit_id' in st.session_state:
                st.markdown("---")
                with st.form("edit_unit_form"):
                    st.markdown("### ✏️ 编辑单位")
                    unit = crud.get_unit_by_id(st.session_state['edit_unit_id'])
                    if unit:
                        col1, col2 = st.columns(2)
                        with col1:
                            new_code = st.text_input("单位代码", value=unit.code or "")
                            new_name = st.text_input("单位名称", value=unit.name or "")
                        with col2:
                            new_desc = st.text_area("描述", value=unit.description or "")

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.form_submit_button("💾 保存", type="primary", width="stretch"):
                                try:
                                    crud.update_unit(unit.id, new_code, new_name, new_desc)
                                    st.session_state['config_success_msg'] = "✅ 单位修改成功！"
                                    st.session_state.pop('edit_unit_id', None)
                                    st.rerun()
                                except Exception as e:
                                    st.session_state['config_error_msg'] = f"❌ 修改失败：{e}"
                                    st.rerun()
                        with col2:
                            if st.form_submit_button("❌ 取消", width="stretch"):
                                st.session_state.pop('edit_unit_id', None)
                                st.rerun()
        else:
            st.info("📭 暂无单位数据")

    # ========== 物料类型管理 ==========
    with tab3:
        if 'add_mt_expanded' not in st.session_state:
            st.session_state['add_mt_expanded'] = False

        with st.expander("➕ 添加新物料类型", expanded=st.session_state['add_mt_expanded']):
            with st.form("add_mt_form"):
                col1, col2 = st.columns(2)
                with col1:
                    code = st.text_input("类型代码 *", placeholder="如 METAL", max_chars=20)
                    name = st.text_input("类型名称 *", placeholder="如 金属材料")
                with col2:
                    desc = st.text_area("描述", placeholder="可选描述信息")

                st.caption("💡 提示：带 * 号的字段为必填项")

                col1, col2 = st.columns([1, 1])
                with col1:
                    submitted = st.form_submit_button("✅ 确认添加", width="stretch", type="primary")
                with col2:
                    cancel_submit = st.form_submit_button("❌ 取消", width="stretch")

                if cancel_submit:
                    st.session_state['add_mt_expanded'] = False
                    st.rerun()

                if submitted:
                    if code and name:
                        try:
                            crud.create_material_type(code.upper(), name, desc)
                            st.session_state['config_success_msg'] = f"✅ 物料类型 {code} 添加成功！"
                            st.session_state['add_mt_expanded'] = False
                            st.rerun()
                        except Exception as e:
                            st.session_state['config_error_msg'] = f"❌ 添加失败：{e}"
                            st.rerun()
                    else:
                        st.warning("⚠️ 代码和名称为必填项")

        # 导入物料类型
        if 'import_mt_expanded' not in st.session_state:
            st.session_state['import_mt_expanded'] = False

        with st.expander("📤 批量导入物料类型", expanded=st.session_state['import_mt_expanded']):
            st.info("💡 支持CSV和Excel文件。必填列：code/编码、name/名称；可选列：description/描述/备注")
            uploaded_file = st.file_uploader("选择文件", type=['csv', 'xlsx', 'xls'], key="mt_upload")
            if uploaded_file:
                df, error = parse_uploaded_file(uploaded_file)
                if error:
                    st.error(error)
                else:
                    st.write(f"📋 预览（共 {len(df)} 条数据）：")
                    st.dataframe(df.head(5), width="stretch")
                    col1, col2 = st.columns([1, 3])
                    with col1:
                        if st.button("🚀 开始导入", type="primary", width="stretch", key="do_import_mt"):
                            with st.spinner("导入中..."):
                                success, fail, errors = import_config_data(df, 'material_type')
                            if success > 0:
                                st.session_state['config_success_msg'] = f"✅ 导入完成：成功 {success} 条，失败 {fail} 条"
                            else:
                                st.session_state['config_error_msg'] = f"❌ 导入失败：{fail} 条数据有误"
                            if errors:
                                st.session_state['config_error_details'] = errors
                            st.session_state['import_mt_expanded'] = False
                            st.rerun()

        mts = crud.get_all_material_types()
        if mts:
            st.markdown("**📋 物料类型列表**")
            data = []
            for mt in mts:
                if mt:
                    data.append({
                        "代码": mt.code or "",
                        "名称": mt.name or "",
                        "描述": mt.description or "-"
                    })
            df = pd.DataFrame(data)

            st.dataframe(df, width="stretch", hide_index=True, height=300)

            st.markdown("---")
            st.markdown("**🔧 操作**")
            mt_options = {mt.id: f"{mt.code} - {mt.name}" for mt in mts if mt and mt.code}
            selected_id = st.selectbox("选择要操作的物料类型", options=list(mt_options.keys()), format_func=lambda x: mt_options.get(x, ""), key="mt_op_sel")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("✏️ 编辑", width="stretch", key="edit_mt"):
                    st.session_state['edit_mt_id'] = selected_id
                    st.rerun()
            with col2:
                if st.button("🗑️ 删除", type="primary", width="stretch", key="del_mt"):
                    if crud.delete_material_type(selected_id):
                        st.session_state['config_success_msg'] = "✅ 物料类型删除成功"
                    else:
                        st.session_state['config_error_msg'] = "❌ 删除失败"
                    st.rerun()

            # 编辑弹窗
            if 'edit_mt_id' in st.session_state:
                st.markdown("---")
                with st.form("edit_mt_form"):
                    st.markdown("### ✏️ 编辑物料类型")
                    mt = crud.get_material_type_by_id(st.session_state['edit_mt_id'])
                    if mt:
                        col1, col2 = st.columns(2)
                        with col1:
                            new_code = st.text_input("类型代码", value=mt.code or "")
                            new_name = st.text_input("类型名称", value=mt.name or "")
                        with col2:
                            new_desc = st.text_area("描述", value=mt.description or "")

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.form_submit_button("💾 保存", type="primary", width="stretch"):
                                try:
                                    crud.update_material_type(mt.id, new_code, new_name, new_desc)
                                    st.session_state['config_success_msg'] = "✅ 物料类型修改成功！"
                                    st.session_state.pop('edit_mt_id', None)
                                    st.rerun()
                                except Exception as e:
                                    st.session_state['config_error_msg'] = f"❌ 修改失败：{e}"
                                    st.rerun()
                        with col2:
                            if st.form_submit_button("❌ 取消", width="stretch"):
                                st.session_state.pop('edit_mt_id', None)
                                st.rerun()
        else:
            st.info("📭 暂无物料类型数据")

    # ========== 区域管理 ==========
    with tab4:
        if 'add_region_expanded' not in st.session_state:
            st.session_state['add_region_expanded'] = False

        with st.expander("➕ 添加新区域", expanded=st.session_state['add_region_expanded']):
            with st.form("add_region_form"):
                col1, col2 = st.columns(2)
                with col1:
                    code = st.text_input("区域代码 *", placeholder="如 CN", max_chars=10)
                    name = st.text_input("区域名称 *", placeholder="如 中国")
                with col2:
                    desc = st.text_area("描述", placeholder="可选描述信息")

                st.caption("💡 提示：带 * 号的字段为必填项")

                col1, col2 = st.columns([1, 1])
                with col1:
                    submitted = st.form_submit_button("✅ 确认添加", width="stretch", type="primary")
                with col2:
                    cancel_submit = st.form_submit_button("❌ 取消", width="stretch")

                if cancel_submit:
                    st.session_state['add_region_expanded'] = False
                    st.rerun()

                if submitted:
                    if code and name:
                        try:
                            crud.create_region(code.upper(), name, desc)
                            st.session_state['config_success_msg'] = f"✅ 区域 {code} 添加成功！"
                            st.session_state['add_region_expanded'] = False
                            st.rerun()
                        except Exception as e:
                            st.session_state['config_error_msg'] = f"❌ 添加失败：{e}"
                            st.rerun()
                    else:
                        st.warning("⚠️ 代码和名称为必填项")

        # 导入区域
        if 'import_region_expanded' not in st.session_state:
            st.session_state['import_region_expanded'] = False

        with st.expander("📤 批量导入区域", expanded=st.session_state['import_region_expanded']):
            st.info("💡 支持CSV和Excel文件。必填列：code/编码、name/名称；可选列：description/描述/备注")
            uploaded_file = st.file_uploader("选择文件", type=['csv', 'xlsx', 'xls'], key="region_upload")
            if uploaded_file:
                df, error = parse_uploaded_file(uploaded_file)
                if error:
                    st.error(error)
                else:
                    st.write(f"📋 预览（共 {len(df)} 条数据）：")
                    st.dataframe(df.head(5), width="stretch")
                    col1, col2 = st.columns([1, 3])
                    with col1:
                        if st.button("🚀 开始导入", type="primary", width="stretch", key="do_import_region"):
                            with st.spinner("导入中..."):
                                success, fail, errors = import_config_data(df, 'region')
                            if success > 0:
                                st.session_state['config_success_msg'] = f"✅ 导入完成：成功 {success} 条，失败 {fail} 条"
                            else:
                                st.session_state['config_error_msg'] = f"❌ 导入失败：{fail} 条数据有误"
                            if errors:
                                st.session_state['config_error_details'] = errors
                            st.session_state['import_region_expanded'] = False
                            st.rerun()

        regions = crud.get_all_regions()
        if regions:
            st.markdown("**📋 区域列表**")
            data = []
            for r in regions:
                if r:
                    data.append({
                        "代码": r.code or "",
                        "名称": r.name or "",
                        "描述": r.description or "-"
                    })
            df = pd.DataFrame(data)

            st.dataframe(df, width="stretch", hide_index=True, height=300)

            st.markdown("---")
            st.markdown("**🔧 操作**")
            region_options = {r.id: f"{r.code} - {r.name}" for r in regions if r and r.code}
            selected_id = st.selectbox("选择要操作的区域", options=list(region_options.keys()), format_func=lambda x: region_options.get(x, ""), key="region_op_sel")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("✏️ 编辑", width="stretch", key="edit_region"):
                    st.session_state['edit_region_id'] = selected_id
                    st.rerun()
            with col2:
                if st.button("🗑️ 删除", type="primary", width="stretch", key="del_region"):
                    if crud.delete_region(selected_id):
                        st.session_state['config_success_msg'] = "✅ 区域删除成功"
                    else:
                        st.session_state['config_error_msg'] = "❌ 删除失败"
                    st.rerun()

            # 编辑弹窗
            if 'edit_region_id' in st.session_state:
                st.markdown("---")
                with st.form("edit_region_form"):
                    st.markdown("### ✏️ 编辑区域")
                    region = crud.get_region_by_id(st.session_state['edit_region_id'])
                    if region:
                        col1, col2 = st.columns(2)
                        with col1:
                            new_code = st.text_input("区域代码", value=region.code or "")
                            new_name = st.text_input("区域名称", value=region.name or "")
                        with col2:
                            new_desc = st.text_area("描述", value=region.description or "")

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.form_submit_button("💾 保存", type="primary", width="stretch"):
                                try:
                                    crud.update_region(region.id, new_code, new_name, new_desc)
                                    st.session_state['config_success_msg'] = "✅ 区域修改成功！"
                                    st.session_state.pop('edit_region_id', None)
                                    st.rerun()
                                except Exception as e:
                                    st.session_state['config_error_msg'] = f"❌ 修改失败：{e}"
                                    st.rerun()
                        with col2:
                            if st.form_submit_button("❌ 取消", width="stretch"):
                                st.session_state.pop('edit_region_id', None)
                                st.rerun()
        else:
            st.info("📭 暂无区域数据")

    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 1rem; color: #6c757d; font-size: 0.85rem;">
        <p style="margin: 0;">© 2026 零件成本管理系统 | 配置数据管理模块</p>
    </div>
    """, unsafe_allow_html=True)
