import streamlit as st
import pandas as pd
from datetime import date
from typing import Optional, Dict, List
import plotly.express as px
import plotly.graph_objects as go

from service import RecordService
from utils import (
    format_amount_display, get_categories_by_type,
    get_all_categories, get_date_range_display,
    string_to_date
)


st.set_page_config(
    page_title="个人智能记账助手",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1.5rem;
        padding-bottom: 0.5rem;
        border-bottom: 3px solid #3498db;
    }
    .stat-card {
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
        transition: transform 0.2s;
    }
    .stat-card:hover {
        transform: translateY(-2px);
    }
    .income-card {
        background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
        border: 2px solid #28a745;
    }
    .expense-card {
        background: linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%);
        border: 2px solid #dc3545;
    }
    .balance-positive {
        background: linear-gradient(135deg, #d1ecf1 0%, #bee5eb 100%);
        border: 2px solid #17a2b8;
    }
    .balance-negative {
        background: linear-gradient(135deg, #fff3cd 0%, #ffeeba 100%);
        border: 2px solid #ffc107;
    }
    .section-header {
        font-size: 1.3rem;
        font-weight: bold;
        color: #2c3e50;
        margin-bottom: 0.8rem;
        padding-bottom: 0.4rem;
        border-bottom: 2px solid #3498db;
    }
    .dataframe-container {
        font-size: 16px;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    if 'service' not in st.session_state:
        st.session_state.service = RecordService()
    
    if 'page' not in st.session_state:
        st.session_state.page = 1
    
    if 'page_size' not in st.session_state:
        st.session_state.page_size = 20
    
    if 'editing_record' not in st.session_state:
        st.session_state.editing_record = None
    
    if 'delete_confirm' not in st.session_state:
        st.session_state.delete_confirm = None
    
    if 'sort_by' not in st.session_state:
        st.session_state.sort_by = 'date'
    
    if 'sort_ascending' not in st.session_state:
        st.session_state.sort_ascending = False


def get_service() -> RecordService:
    return st.session_state.service


def render_sidebar():
    st.sidebar.markdown("## 🔍 筛选条件")
    
    today = date.today()
    month_start = date(today.year, today.month, 1)
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        start_date = st.date_input(
            "开始日期",
            value=month_start,
            key="filter_start"
        )
    with col2:
        end_date = st.date_input(
            "结束日期",
            value=today,
            key="filter_end"
        )
    
    st.sidebar.markdown("---")
    
    record_type = st.sidebar.selectbox(
        "📊 类型筛选",
        ["全部", "收入", "支出"],
        index=0,
        key="filter_type"
    )
    
    if record_type == "全部":
        all_categories = ["全部"] + get_all_categories()
    else:
        all_categories = ["全部"] + get_categories_by_type(record_type)
    
    category = st.sidebar.selectbox(
        "🏷️ 类别筛选",
        all_categories,
        index=0,
        key="filter_category"
    )
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📄 分页设置")
    
    page_size = st.sidebar.selectbox(
        "每页显示条数",
        [10, 20, 50],
        index=1,
        key="page_size_selector"
    )
    
    if page_size != st.session_state.page_size:
        st.session_state.page_size = page_size
        st.session_state.page = 1
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔄 排序设置")
    
    sort_by = st.sidebar.selectbox(
        "按列排序",
        ["date", "amount", "type", "category"],
        format_func=lambda x: {
            'date': '日期',
            'amount': '金额',
            'type': '类型',
            'category': '类别'
        }.get(x, x),
        index=0,
        key="sort_by_selector"
    )
    
    sort_ascending = st.sidebar.checkbox(
        "升序排列",
        value=st.session_state.sort_ascending,
        key="sort_ascending_checkbox"
    )
    
    st.session_state.sort_by = sort_by
    st.session_state.sort_ascending = sort_ascending
    
    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 重置所有筛选", use_container_width=True):
        st.session_state.page = 1
        st.rerun()
    
    return {
        'start_date': start_date,
        'end_date': end_date,
        'record_type': None if record_type == "全部" else record_type,
        'category': None if category == "全部" else category
    }


def render_add_record():
    st.markdown('<p class="section-header">📝 添加新记录</p>', unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        add_type = st.selectbox(
            "类型",
            ["支出", "收入"],
            index=0,
            key="add_type_select"
        )
    
    with col2:
        add_amount = st.number_input(
            "金额 (元)",
            min_value=0.0,
            format="%.2f",
            step=0.01,
            key="add_amount_input"
        )
    
    with col3:
        categories = get_categories_by_type(add_type)
        add_category = st.selectbox(
            "类别",
            categories,
            key="add_category_select"
        )
    
    with col4:
        add_date = st.date_input(
            "日期",
            value=date.today(),
            key="add_date_input"
        )
    
    col_note, col_btn, _ = st.columns([3, 1, 2])
    
    with col_note:
        add_note = st.text_input(
            "备注 (可选)",
            key="add_note_input",
            placeholder="输入备注信息..."
        )
    
    with col_btn:
        st.write("")
        st.write("")
        if st.button("✅ 添加记录", type="primary", use_container_width=True):
            if add_amount <= 0:
                st.error("请输入有效的金额（大于0）")
            else:
                service = get_service()
                success, msg = service.add_record(
                    record_type=add_type,
                    amount=add_amount,
                    category=add_category,
                    note=add_note,
                    record_date=add_date
                )
                if success:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)


def render_edit_record():
    if st.session_state.editing_record is None:
        return
    
    record = st.session_state.editing_record
    
    st.markdown(f'<p class="section-header">✏️ 编辑记录 (ID: {record["id"]})</p>', unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        edit_type = st.selectbox(
            "类型",
            ["支出", "收入"],
            index=0 if record['type'] == '支出' else 1,
            key="edit_type_select"
        )
    
    with col2:
        edit_amount = st.number_input(
            "金额 (元)",
            min_value=0.0,
            format="%.2f",
            step=0.01,
            value=float(record['amount']),
            key="edit_amount_input"
        )
    
    with col3:
        categories = get_categories_by_type(edit_type)
        current_idx = 0
        if record['category'] in categories:
            current_idx = categories.index(record['category'])
        edit_category = st.selectbox(
            "类别",
            categories,
            index=current_idx,
            key="edit_category_select"
        )
    
    with col4:
        try:
            current_date = string_to_date(record['date'])
        except:
            current_date = date.today()
        edit_date = st.date_input(
            "日期",
            value=current_date,
            key="edit_date_input"
        )
    
    col_note, col_btn1, col_btn2, _ = st.columns([3, 1, 1, 2])
    
    with col_note:
        edit_note = st.text_input(
            "备注 (可选)",
            value=record['note'] or "",
            key="edit_note_input"
        )
    
    with col_btn1:
        st.write("")
        st.write("")
        if st.button("💾 保存修改", type="primary", use_container_width=True):
            service = get_service()
            success, msg = service.update_record(
                record_id=record['id'],
                record_type=edit_type,
                amount=edit_amount,
                category=edit_category,
                note=edit_note,
                record_date=edit_date
            )
            if success:
                st.success(msg)
                st.session_state.editing_record = None
                st.rerun()
            else:
                st.error(msg)
    
    with col_btn2:
        st.write("")
        st.write("")
        if st.button("❌ 取消", use_container_width=True):
            st.session_state.editing_record = None
            st.rerun()


def render_delete_confirm():
    if st.session_state.delete_confirm is None:
        return
    
    record_id = st.session_state.delete_confirm
    service = get_service()
    record = service.get_record(record_id)
    
    if record:
        st.warning(f"⚠️ 确认删除以下记录？")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("ID", record['id'])
        with col2:
            st.metric("日期", record['date'])
        with col3:
            st.metric("类型", record['type'])
        with col4:
            amount_str, color = format_amount_display(record['amount'], record['type'])
            st.metric("金额", amount_str, delta_color="inverse")
        
        st.metric("类别", record['category'])
        if record['note']:
            st.metric("备注", record['note'])
        
        col_btn1, col_btn2, _ = st.columns([1, 1, 3])
        
        with col_btn1:
            if st.button("✅ 确认删除", type="primary", use_container_width=True):
                success, msg = service.delete_record(record_id)
                if success:
                    st.success(msg)
                    st.session_state.delete_confirm = None
                    st.session_state.page = 1
                    st.rerun()
                else:
                    st.error(msg)
        
        with col_btn2:
            if st.button("❌ 取消删除", use_container_width=True):
                st.session_state.delete_confirm = None
                st.rerun()


def render_records_table(filters: Dict):
    st.markdown('<p class="section-header">📋 记账记录</p>', unsafe_allow_html=True)
    
    service = get_service()
    
    records, total_pages, total_items = service.get_records_paginated(
        page=st.session_state.page,
        page_size=st.session_state.page_size,
        start_date=filters['start_date'],
        end_date=filters['end_date'],
        record_type=filters['record_type'],
        category=filters['category'],
        sort_by=st.session_state.sort_by,
        sort_ascending=st.session_state.sort_ascending
    )
    
    if not records:
        st.info("暂无记录，添加你的第一笔收支记录吧！")
        return
    
    date_range = get_date_range_display(filters['start_date'], filters['end_date'])
    st.info(f"📅 当前统计范围: {date_range} | 共 {total_items} 条记录")
    
    if records:
        display_data = []
        for r in records:
            amount_str, color = format_amount_display(r['amount'], r['type'])
            display_data.append({
                "ID": r['id'],
                "日期": r['date'],
                "类型": r['type'],
                "类别": r['category'],
                "金额": amount_str,
                "备注": r['note'] or ""
            })
        
        df = pd.DataFrame(display_data)
        df = df.set_index("ID")
        
        st.dataframe(
            df,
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
    
    st.markdown("### 🔧 操作记录")
    
    record_ids = [r['id'] for r in records]
    
    cols_per_row = 3
    for i in range(0, len(records), cols_per_row):
        row_records = records[i:i+cols_per_row]
        row_cols = st.columns(cols_per_row)
        
        for j, record in enumerate(row_records):
            with row_cols[j]:
                amount_str, color = format_amount_display(record['amount'], record['type'])
                type_icon = "💰" if record['type'] == "收入" else "💸"
                
                st.markdown(
                    f"""<div style="
                        border: 1px solid #e0e0e0; 
                        border-radius: 10px; 
                        padding: 12px; 
                        margin-bottom: 10px;
                        background-color: #fafafa;
                    ">
                        <strong>ID: {record['id']}</strong> | {record['date']}<br>
                        <span style="font-weight:bold;">
                            {type_icon} {record['type']}: {amount_str}
                        </span><br>
                        <span style="color:#666; font-size:0.9rem;">
                            类别: {record['category']}
                            {f' | 备注: {record["note"]}' if record['note'] else ''}
                        </span>
                    </div>""", 
                    unsafe_allow_html=True
                )
                
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button(f"✏️ 编辑", key=f"edit_{record['id']}", use_container_width=True):
                        st.session_state.editing_record = record
                        st.rerun()
                with col_btn2:
                    if st.button(f"🗑️ 删除", key=f"del_{record['id']}", use_container_width=True):
                        st.session_state.delete_confirm = record['id']
                        st.rerun()
    
    st.markdown("---")
    
    col_pages = st.columns([2, 1, 1, 1, 2])
    
    with col_pages[1]:
        if st.button("◀️ 上一页", disabled=(st.session_state.page <= 1), use_container_width=True):
            st.session_state.page = max(1, st.session_state.page - 1)
            st.rerun()
    
    with col_pages[2]:
        st.markdown(f"""<div style="text-align:center; padding:8px; background-color:#f0f2f6; border-radius:5px;">
            第 <strong>{st.session_state.page}</strong> / {total_pages} 页
        </div>""", unsafe_allow_html=True)
    
    with col_pages[3]:
        if st.button("下一页 ▶️", disabled=(st.session_state.page >= total_pages), use_container_width=True):
            st.session_state.page = min(total_pages, st.session_state.page + 1)
            st.rerun()


def render_statistics(filters: Dict):
    st.markdown('<p class="section-header">📊 统计分析</p>', unsafe_allow_html=True)
    
    service = get_service()
    
    stats = service.get_statistics(
        start_date=filters['start_date'],
        end_date=filters['end_date']
    )
    
    date_range = get_date_range_display(filters['start_date'], filters['end_date'])
    st.info(f"📅 统计范围: {date_range} | 共 {stats['record_count']} 条记录")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
        <div class="stat-card income-card">
            <h3>💰 总收入</h3>
            <h2 style="color: #28a745; font-size:1.8rem;">¥{stats['total_income']:,.2f}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="stat-card expense-card">
            <h3>💸 总支出</h3>
            <h2 style="color: #dc3545; font-size:1.8rem;">¥{stats['total_expense']:,.2f}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    balance_class = "balance-positive" if stats['balance'] >= 0 else "balance-negative"
    balance_color = "#17a2b8" if stats['balance'] >= 0 else "#ffc107"
    balance_sign = "+" if stats['balance'] >= 0 else ""
    
    with col3:
        st.markdown(f"""
        <div class="stat-card {balance_class}">
            <h3>📈 结余</h3>
            <h2 style="color: {balance_color}; font-size:1.8rem;">{balance_sign}¥{stats['balance']:,.2f}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        if stats['income_by_category']:
            income_df = pd.DataFrame([
                {'category': k, 'amount': v} 
                for k, v in stats['income_by_category'].items()
            ]).sort_values('amount', ascending=False)
            
            fig_income_pie = px.pie(
                income_df,
                values='amount',
                names='category',
                title='📈 收入分类占比',
                color_discrete_sequence=px.colors.sequential.Greens,
                hole=0.4
            )
            fig_income_pie.update_traces(
                textposition='inside', 
                textinfo='percent+label',
                texttemplate='%{label}<br>%{percent}<br>¥%{value:,.2f}'
            )
            st.plotly_chart(fig_income_pie, use_container_width=True)
        else:
            st.info("📭 暂无收入数据")
    
    with chart_col2:
        if stats['expense_by_category']:
            expense_df = pd.DataFrame([
                {'category': k, 'amount': v} 
                for k, v in stats['expense_by_category'].items()
            ]).sort_values('amount', ascending=False)
            
            fig_expense_pie = px.pie(
                expense_df,
                values='amount',
                names='category',
                title='📉 支出分类占比',
                color_discrete_sequence=px.colors.sequential.Reds,
                hole=0.4
            )
            fig_expense_pie.update_traces(
                textposition='inside', 
                textinfo='percent+label',
                texttemplate='%{label}<br>%{percent}<br>¥%{value:,.2f}'
            )
            st.plotly_chart(fig_expense_pie, use_container_width=True)
        else:
            st.info("📭 暂无支出数据")
    
    st.markdown("---")
    
    bar_col1, bar_col2 = st.columns(2)
    
    with bar_col1:
        if stats['income_by_category']:
            fig_income_bar = px.bar(
                income_df,
                x='category',
                y='amount',
                title='💰 收入统计 (按类别)',
                text='amount',
                color='category',
                color_discrete_sequence=px.colors.sequential.Greens
            )
            fig_income_bar.update_traces(
                texttemplate='¥%{text:,.2f}', 
                textposition='outside'
            )
            fig_income_bar.update_layout(showlegend=False, xaxis_title='类别', yaxis_title='金额 (元)')
            st.plotly_chart(fig_income_bar, use_container_width=True)
    
    with bar_col2:
        if stats['expense_by_category']:
            fig_expense_bar = px.bar(
                expense_df,
                x='category',
                y='amount',
                title='💸 支出统计 (按类别)',
                text='amount',
                color='category',
                color_discrete_sequence=px.colors.sequential.Reds
            )
            fig_expense_bar.update_traces(
                texttemplate='¥%{text:,.2f}', 
                textposition='outside'
            )
            fig_expense_bar.update_layout(showlegend=False, xaxis_title='类别', yaxis_title='金额 (元)')
            st.plotly_chart(fig_expense_bar, use_container_width=True)
    
    st.markdown("---")
    st.markdown("### 📅 每日趋势")
    
    daily_trend = service.get_daily_trend(
        start_date=filters['start_date'],
        end_date=filters['end_date']
    )
    
    if not daily_trend.empty:
        fig_trend = go.Figure()
        
        if daily_trend['收入'].sum() > 0:
            fig_trend.add_trace(go.Scatter(
                x=daily_trend.index,
                y=daily_trend['收入'],
                mode='lines+markers',
                name='收入',
                line=dict(color='#28a745', width=3),
                marker=dict(size=8, color='#28a745'),
                fill='tozeroy',
                fillcolor='rgba(40, 167, 69, 0.1)'
            ))
        
        if daily_trend['支出'].sum() > 0:
            fig_trend.add_trace(go.Scatter(
                x=daily_trend.index,
                y=daily_trend['支出'],
                mode='lines+markers',
                name='支出',
                line=dict(color='#dc3545', width=3),
                marker=dict(size=8, color='#dc3545'),
                fill='tozeroy',
                fillcolor='rgba(220, 53, 69, 0.1)'
            ))
        
        fig_trend.update_layout(
            title='📈 每日收支趋势',
            xaxis_title='日期',
            yaxis_title='金额 (元)',
            hovermode='x unified',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
        )
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("📭 暂无数据可用于趋势分析")


def main():
    init_session_state()
    
    st.markdown('<h1 class="main-header">💰 个人智能记账助手</h1>', unsafe_allow_html=True)
    
    filters = render_sidebar()
    
    if st.session_state.editing_record is not None:
        render_edit_record()
        st.markdown("---")
    
    if st.session_state.delete_confirm is not None:
        render_delete_confirm()
        st.markdown("---")
    
    if st.session_state.editing_record is None:
        render_add_record()
        st.markdown("---")
    
    render_records_table(filters)
    st.markdown("---")
    
    render_statistics(filters)


if __name__ == "__main__":
    main()
