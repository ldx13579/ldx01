import streamlit as st
import pandas as pd
from datetime import datetime, date
from typing import Optional, Dict, List
import plotly.express as px
import plotly.graph_objects as go
from database import Database, PRESET_CATEGORIES

st.set_page_config(
    page_title="个人智能记账助手",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stat-card {
        border-radius: 10px;
        padding: 1.5rem;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .income-card {
        background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
        border: 1px solid #28a745;
    }
    .expense-card {
        background: linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%);
        border: 1px solid #dc3545;
    }
    .balance-positive {
        background: linear-gradient(135deg, #d1ecf1 0%, #bee5eb 100%);
        border: 1px solid #17a2b8;
    }
    .balance-negative {
        background: linear-gradient(135deg, #fff3cd 0%, #ffeeba 100%);
        border: 1px solid #ffc107;
    }
    .stDataFrame {
        font-size: 16px !important;
    }
    .section-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #2c3e50;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #3498db;
    }
    .filter-label {
        font-size: 1rem;
        font-weight: bold;
        color: #34495e;
    }
</style>
""", unsafe_allow_html=True)

if 'db' not in st.session_state:
    st.session_state.db = Database()

if 'editing_record' not in st.session_state:
    st.session_state.editing_record = None

if 'delete_confirm' not in st.session_state:
    st.session_state.delete_confirm = None

if 'sort_column' not in st.session_state:
    st.session_state.sort_column = 'date'

if 'sort_ascending' not in st.session_state:
    st.session_state.sort_ascending = False


def add_record_ui():
    st.markdown('<p class="section-header">📝 添加新记录</p>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        record_type = st.selectbox("类型", ["支出", "收入"], index=0, key="add_type")
        amount = st.number_input("金额 (元)", min_value=0.0, format="%.2f", step=0.01, key="add_amount")
    
    with col2:
        categories = PRESET_CATEGORIES[record_type]
        category = st.selectbox("类别", categories, key="add_category")
        record_date = st.date_input("日期", value=date.today(), key="add_date")
    
    with col3:
        note = st.text_input("备注 (可选)", key="add_note")
        st.write("")
        st.write("")
        submit = st.button("✅ 添加记录", type="primary", use_container_width=True)
    
    if submit:
        if amount <= 0:
            st.error("请输入有效的金额！")
        else:
            try:
                st.session_state.db.add_record(
                    record_type=record_type,
                    amount=amount,
                    category=category,
                    note=note,
                    date=record_date.strftime('%Y-%m-%d')
                )
                st.success(f"记录添加成功！{record_type}: ¥{amount:.2f}")
                st.rerun()
            except Exception as e:
                st.error(f"添加失败: {str(e)}")


def edit_record_ui():
    if st.session_state.editing_record is None:
        return
    
    record = st.session_state.editing_record
    st.markdown(f'<p class="section-header">✏️ 编辑记录 (ID: {record["id"]})</p>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        edit_type = st.selectbox("类型", ["支出", "收入"], 
                                  index=0 if record['type'] == '支出' else 1, 
                                  key="edit_type")
        edit_amount = st.number_input("金额 (元)", min_value=0.0, format="%.2f", step=0.01,
                                        value=float(record['amount']), key="edit_amount")
    
    with col2:
        edit_categories = PRESET_CATEGORIES[edit_type]
        default_category_idx = 0
        if record['category'] in edit_categories:
            default_category_idx = edit_categories.index(record['category'])
        
        edit_category = st.selectbox("类别", edit_categories, 
                                      index=default_category_idx, key="edit_category")
        
        try:
            edit_date = datetime.strptime(record['date'], '%Y-%m-%d').date()
        except:
            edit_date = date.today()
        
        edit_date = st.date_input("日期", value=edit_date, key="edit_date")
    
    with col3:
        edit_note = st.text_input("备注 (可选)", value=record['note'] or "", key="edit_note")
        st.write("")
        st.write("")
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            save_edit = st.button("💾 保存修改", type="primary", use_container_width=True)
        with col_btn2:
            cancel_edit = st.button("❌ 取消", use_container_width=True)
    
    if save_edit:
        try:
            st.session_state.db.update_record(
                record_id=record['id'],
                record_type=edit_type,
                amount=edit_amount,
                category=edit_category,
                note=edit_note,
                date=edit_date.strftime('%Y-%m-%d')
            )
            st.success("记录更新成功！")
            st.session_state.editing_record = None
            st.rerun()
        except Exception as e:
            st.error(f"更新失败: {str(e)}")
    
    if cancel_edit:
        st.session_state.editing_record = None
        st.rerun()


def get_filtered_records(start_date: date, end_date: date, 
                          filter_type: str, filter_category: str):
    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')
    
    rec_type = None if filter_type == "全部" else filter_type
    category = None if filter_category == "全部" else filter_category
    
    records = st.session_state.db.get_records(
        start_date=start_str,
        end_date=end_str,
        record_type=rec_type,
        category=category
    )
    
    return records


def records_to_dataframe(records: List[Dict]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame(columns=['id', '日期', '类型', '类别', '金额', '备注'])
    
    df = pd.DataFrame(records)
    df = df.rename(columns={
        'date': '日期',
        'type': '类型',
        'category': '类别',
        'amount': '金额',
        'note': '备注'
    })
    
    df['金额_显示'] = df.apply(
        lambda x: f"+¥{x['金额']:.2f}" if x['类型'] == '收入' else f"-¥{x['金额']:.2f}", 
        axis=1
    )
    
    return df


def sort_dataframe(df: pd.DataFrame, sort_column: str, ascending: bool) -> pd.DataFrame:
    if df.empty:
        return df
    
    sort_map = {
        '日期': '日期',
        '金额': '金额',
        '类型': '类型',
        '类别': '类别'
    }
    
    actual_col = sort_map.get(sort_column, '日期')
    
    if actual_col in df.columns:
        df = df.sort_values(by=actual_col, ascending=ascending)
    
    return df


def records_table_ui(df: pd.DataFrame):
    st.markdown('<p class="section-header">📋 记账记录</p>', unsafe_allow_html=True)
    
    if df.empty:
        st.info("暂无记录，添加你的第一笔收支记录吧！")
        return
    
    col_sort1, col_sort2, _ = st.columns([2, 2, 4])
    
    with col_sort1:
        sort_column = st.selectbox(
            "按列排序",
            ['日期', '金额', '类型', '类别'],
            index=0 if st.session_state.sort_column == 'date' else 
                  1 if st.session_state.sort_column == '金额' else
                  2 if st.session_state.sort_column == '类型' else 3,
            key="sort_column_selector"
        )
    
    with col_sort2:
        sort_order = st.selectbox(
            "排序方式",
            ['降序 ↓', '升序 ↑'],
            index=0 if not st.session_state.sort_ascending else 1,
            key="sort_order_selector"
        )
    
    st.session_state.sort_column = sort_column
    st.session_state.sort_ascending = sort_order == '升序 ↑'
    
    df_sorted = sort_dataframe(df, sort_column, st.session_state.sort_ascending)
    
    display_df = df_sorted[['id', '日期', '类型', '类别', '金额_显示', '备注']].copy()
    display_df = display_df.rename(columns={
        'id': 'ID',
        '金额_显示': '金额'
    })
    
    st.dataframe(
        display_df.set_index('ID'),
        use_container_width=True,
        height=400,
        column_config={
            "日期": st.column_config.DateColumn("日期", format="YYYY-MM-DD"),
            "类型": st.column_config.TextColumn("类型"),
            "类别": st.column_config.TextColumn("类别"),
            "金额": st.column_config.TextColumn("金额"),
            "备注": st.column_config.TextColumn("备注")
        }
    )
    
    st.markdown("### 操作记录")
    
    record_ids = df_sorted['id'].tolist()
    dates = df_sorted['日期'].tolist()
    types = df_sorted['类型'].tolist()
    amounts = df_sorted['金额'].tolist()
    categories = df_sorted['类别'].tolist()
    
    cols_per_row = 3
    for i in range(0, len(record_ids), cols_per_row):
        row_records = record_ids[i:i+cols_per_row]
        row_cols = st.columns(cols_per_row)
        
        for j, record_id in enumerate(row_records):
            with row_cols[j]:
                idx = i + j
                type_label = "💰" if types[idx] == "收入" else "💸"
                amount_color = "green" if types[idx] == "收入" else "red"
                sign = "+" if types[idx] == "收入" else "-"
                
                st.markdown(
                    f"""<div style="
                        border: 1px solid #e0e0e0; 
                        border-radius: 8px; 
                        padding: 10px; 
                        margin-bottom: 10px;
                        background-color: #fafafa;
                    ">
                        <strong>ID: {record_id}</strong> | {dates[idx]}<br>
                        <span style="color:{amount_color}; font-weight:bold;">
                            {type_label} {types[idx]}: {sign}¥{amounts[idx]:.2f}
                        </span><br>
                        <span style="color:#666;">类别: {categories[idx]}</span>
                    </div>""", 
                    unsafe_allow_html=True
                )
                
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button(f"✏️ 编辑", key=f"edit_{record_id}", use_container_width=True):
                        record = st.session_state.db.get_record(record_id)
                        st.session_state.editing_record = record
                        st.rerun()
                with col_btn2:
                    if st.button(f"🗑️ 删除", key=f"del_{record_id}", use_container_width=True):
                        st.session_state.delete_confirm = record_id
                        st.rerun()


def delete_confirm_ui():
    if st.session_state.delete_confirm is None:
        return
    
    record_id = st.session_state.delete_confirm
    record = st.session_state.db.get_record(record_id)
    
    if record:
        st.warning(f"⚠️ 确认删除以下记录？")
        st.json({
            "ID": record['id'],
            "日期": record['date'],
            "类型": record['type'],
            "类别": record['category'],
            "金额": f"¥{record['amount']:.2f}",
            "备注": record['note'] or "无"
        })
        
        col1, col2, _ = st.columns([1, 1, 3])
        with col1:
            if st.button("✅ 确认删除", type="primary", use_container_width=True):
                if st.session_state.db.delete_record(record_id):
                    st.success(f"记录 {record_id} 已删除！")
                    st.session_state.delete_confirm = None
                    st.rerun()
                else:
                    st.error("删除失败！")
        with col2:
            if st.button("❌ 取消", use_container_width=True):
                st.session_state.delete_confirm = None
                st.rerun()


def statistics_ui(records: List[Dict], start_date: date, end_date: date):
    st.markdown('<p class="section-header">📊 统计分析</p>', unsafe_allow_html=True)
    
    total_income = sum(r['amount'] for r in records if r['type'] == '收入')
    total_expense = sum(r['amount'] for r in records if r['type'] == '支出')
    balance = total_income - total_expense
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
        <div class="stat-card income-card">
            <h3>💰 总收入</h3>
            <h2 style="color: #28a745;">¥{total_income:,.2f}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="stat-card expense-card">
            <h3>💸 总支出</h3>
            <h2 style="color: #dc3545;">¥{total_expense:,.2f}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    balance_class = "balance-positive" if balance >= 0 else "balance-negative"
    balance_color = "#17a2b8" if balance >= 0 else "#ffc107"
    balance_sign = "+" if balance >= 0 else ""
    
    with col3:
        st.markdown(f"""
        <div class="stat-card {balance_class}">
            <h3>📈 结余</h3>
            <h2 style="color: {balance_color};">{balance_sign}¥{balance:,.2f}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    st.info(f"📅 统计范围: {start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}")
    
    if records:
        chart_col1, chart_col2 = st.columns(2)
        
        income_records = [r for r in records if r['type'] == '收入']
        expense_records = [r for r in records if r['type'] == '支出']
        
        with chart_col1:
            if income_records:
                income_df = pd.DataFrame(income_records)
                income_by_category = income_df.groupby('category')['amount'].sum().reset_index()
                income_by_category = income_by_category.sort_values('amount', ascending=False)
                
                fig_income_pie = px.pie(
                    income_by_category,
                    values='amount',
                    names='category',
                    title='📈 收入分类占比',
                    color_discrete_sequence=px.colors.sequential.Greens
                )
                fig_income_pie.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig_income_pie, use_container_width=True)
            else:
                st.info("暂无收入数据")
        
        with chart_col2:
            if expense_records:
                expense_df = pd.DataFrame(expense_records)
                expense_by_category = expense_df.groupby('category')['amount'].sum().reset_index()
                expense_by_category = expense_by_category.sort_values('amount', ascending=False)
                
                fig_expense_pie = px.pie(
                    expense_by_category,
                    values='amount',
                    names='category',
                    title='📉 支出分类占比',
                    color_discrete_sequence=px.colors.sequential.Reds
                )
                fig_expense_pie.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig_expense_pie, use_container_width=True)
            else:
                st.info("暂无支出数据")
        
        st.markdown("---")
        bar_col1, bar_col2 = st.columns(2)
        
        with bar_col1:
            if income_records:
                fig_income_bar = px.bar(
                    income_by_category,
                    x='category',
                    y='amount',
                    title='💰 收入统计 (按类别)',
                    text='amount',
                    color='category',
                    color_discrete_sequence=px.colors.sequential.Greens
                )
                fig_income_bar.update_traces(texttemplate='¥%{text:,.2f}', textposition='outside')
                fig_income_bar.update_layout(showlegend=False)
                st.plotly_chart(fig_income_bar, use_container_width=True)
        
        with bar_col2:
            if expense_records:
                fig_expense_bar = px.bar(
                    expense_by_category,
                    x='category',
                    y='amount',
                    title='💸 支出统计 (按类别)',
                    text='amount',
                    color='category',
                    color_discrete_sequence=px.colors.sequential.Reds
                )
                fig_expense_bar.update_traces(texttemplate='¥%{text:,.2f}', textposition='outside')
                fig_expense_bar.update_layout(showlegend=False)
                st.plotly_chart(fig_expense_bar, use_container_width=True)
        
        st.markdown("---")
        st.markdown("### 📅 每日趋势")
        
        df = pd.DataFrame(records)
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            daily_summary = df.groupby(['date', 'type'])['amount'].sum().reset_index()
            daily_pivot = daily_summary.pivot(index='date', columns='type', values='amount').fillna(0)
            
            for col in ['收入', '支出']:
                if col not in daily_pivot.columns:
                    daily_pivot[col] = 0
            
            daily_pivot = daily_pivot.sort_index()
            
            fig_trend = go.Figure()
            
            if daily_pivot['收入'].sum() > 0:
                fig_trend.add_trace(go.Scatter(
                    x=daily_pivot.index,
                    y=daily_pivot['收入'],
                    mode='lines+markers',
                    name='收入',
                    line=dict(color='#28a745', width=3),
                    marker=dict(size=8)
                ))
            
            if daily_pivot['支出'].sum() > 0:
                fig_trend.add_trace(go.Scatter(
                    x=daily_pivot.index,
                    y=daily_pivot['支出'],
                    mode='lines+markers',
                    name='支出',
                    line=dict(color='#dc3545', width=3),
                    marker=dict(size=8)
                ))
            
            fig_trend.update_layout(
                title='📈 每日收支趋势',
                xaxis_title='日期',
                yaxis_title='金额 (元)',
                hovermode='x unified'
            )
            st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("暂无数据可用于统计分析")


def main():
    st.markdown('<h1 class="main-header">💰 个人智能记账助手</h1>', unsafe_allow_html=True)
    
    with st.sidebar:
        st.markdown("## 🔍 筛选条件")
        st.markdown('<p class="filter-label">日期范围</p>', unsafe_allow_html=True)
        
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            start_date = st.date_input(
                "开始日期",
                value=date(date.today().year, date.today().month, 1),
                key="filter_start"
            )
        with col_d2:
            end_date = st.date_input(
                "结束日期",
                value=date.today(),
                key="filter_end"
            )
        
        st.markdown('<p class="filter-label">类型筛选</p>', unsafe_allow_html=True)
        filter_type = st.selectbox(
            "类型",
            ["全部", "收入", "支出"],
            index=0,
            key="filter_type"
        )
        
        st.markdown('<p class="filter-label">类别筛选</p>', unsafe_allow_html=True)
        
        if filter_type == "全部":
            all_categories = ["全部"] + PRESET_CATEGORIES['收入'] + PRESET_CATEGORIES['支出']
            all_categories = list(dict.fromkeys(all_categories))
        else:
            all_categories = ["全部"] + PRESET_CATEGORIES[filter_type]
        
        filter_category = st.selectbox(
            "类别",
            all_categories,
            index=0,
            key="filter_category"
        )
        
        st.markdown("---")
        if st.button("🔄 重置筛选", use_container_width=True):
            st.rerun()
        
        st.markdown("---")
        st.markdown("### 📖 使用说明")
        st.markdown("""
        1. 在顶部添加新记录
        2. 使用侧边栏筛选记录
        3. 点击每条记录下方的按钮进行编辑/删除
        4. 查看统计图表了解收支情况
        """)
    
    if st.session_state.editing_record is not None:
        edit_record_ui()
        st.markdown("---")
    else:
        add_record_ui()
        st.markdown("---")
    
    if st.session_state.delete_confirm is not None:
        delete_confirm_ui()
        st.markdown("---")
    
    records = get_filtered_records(start_date, end_date, filter_type, filter_category)
    df = records_to_dataframe(records)
    
    records_table_ui(df)
    st.markdown("---")
    
    statistics_ui(records, start_date, end_date)


if __name__ == "__main__":
    main()
