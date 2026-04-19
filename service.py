from datetime import date
from typing import List, Dict, Optional, Tuple
import pandas as pd

from database import Database
from utils import (
    format_amount, format_amount_display,
    validate_amount, validate_date,
    date_to_string, string_to_date,
    get_preset_categories, get_categories_by_type,
    get_all_categories, paginate_list
)


class RecordService:
    def __init__(self, db: Database = None):
        self.db = db or Database()

    def add_record(self, record_type: str, amount: float, category: str,
                   note: str = "", record_date: date = None) -> Tuple[bool, str]:
        if amount <= 0:
            return False, "金额必须大于0"
        
        categories = get_categories_by_type(record_type)
        if category not in categories:
            return False, f"类别 '{category}' 不是有效的 '{record_type}' 类别"
        
        try:
            date_str = date_to_string(record_date) if record_date else None
            self.db.add_record(
                record_type=record_type,
                amount=amount,
                category=category,
                note=note,
                date=date_str
            )
            return True, "记录添加成功"
        except Exception as e:
            return False, f"添加失败: {str(e)}"

    def update_record(self, record_id: int, record_type: str, amount: float,
                      category: str, note: str, record_date: date) -> Tuple[bool, str]:
        if amount <= 0:
            return False, "金额必须大于0"
        
        categories = get_categories_by_type(record_type)
        if category not in categories:
            return False, f"类别 '{category}' 不是有效的 '{record_type}' 类别"
        
        try:
            date_str = date_to_string(record_date)
            success = self.db.update_record(
                record_id=record_id,
                record_type=record_type,
                amount=amount,
                category=category,
                note=note,
                date=date_str
            )
            if success:
                return True, "记录更新成功"
            return False, "记录不存在"
        except Exception as e:
            return False, f"更新失败: {str(e)}"

    def delete_record(self, record_id: int) -> Tuple[bool, str]:
        try:
            success = self.db.delete_record(record_id)
            if success:
                return True, "记录删除成功"
            return False, "记录不存在"
        except Exception as e:
            return False, f"删除失败: {str(e)}"

    def get_record(self, record_id: int) -> Optional[Dict]:
        record = self.db.get_record(record_id)
        if record:
            return record
        return None

    def get_records(self, start_date: date = None, end_date: date = None,
                    record_type: str = None, category: str = None) -> List[Dict]:
        start_str = date_to_string(start_date) if start_date else None
        end_str = date_to_string(end_date) if end_date else None
        
        records = self.db.get_records(
            start_date=start_str,
            end_date=end_str,
            record_type=record_type,
            category=category
        )
        
        return records

    def get_records_paginated(self, page: int = 1, page_size: int = 20,
                               start_date: date = None, end_date: date = None,
                               record_type: str = None, category: str = None,
                               sort_by: str = 'date', sort_ascending: bool = False) -> Tuple[List[Dict], int, int]:
        records = self.get_records(
            start_date=start_date,
            end_date=end_date,
            record_type=record_type,
            category=category
        )
        
        if records:
            df = pd.DataFrame(records)
            sort_map = {
                'date': 'date',
                'amount': 'amount',
                'type': 'type',
                'category': 'category'
            }
            actual_col = sort_map.get(sort_by, 'date')
            if actual_col in df.columns:
                df = df.sort_values(by=actual_col, ascending=sort_ascending)
            records = df.to_dict('records')
        
        paginated_records, total_pages, total_items = paginate_list(
            records, page, page_size
        )
        
        return paginated_records, total_pages, total_items

    def get_statistics(self, start_date: date, end_date: date) -> Dict:
        start_str = date_to_string(start_date)
        end_str = date_to_string(end_date)
        
        records = self.db.get_records(
            start_date=start_str,
            end_date=end_str
        )
        
        total_income = sum(r['amount'] for r in records if r['type'] == '收入')
        total_expense = sum(r['amount'] for r in records if r['type'] == '支出')
        
        income_by_category = {}
        expense_by_category = {}
        
        for record in records:
            if record['type'] == '收入':
                cat = record['category']
                income_by_category[cat] = income_by_category.get(cat, 0) + record['amount']
            else:
                cat = record['category']
                expense_by_category[cat] = expense_by_category.get(cat, 0) + record['amount']
        
        return {
            'total_income': round(total_income, 2),
            'total_expense': round(total_expense, 2),
            'balance': round(total_income - total_expense, 2),
            'income_by_category': {k: round(v, 2) for k, v in income_by_category.items()},
            'expense_by_category': {k: round(v, 2) for k, v in expense_by_category.items()},
            'record_count': len(records),
            'date_range': f"{date_to_string(start_date)} 至 {date_to_string(end_date)}"
        }

    def get_daily_trend(self, start_date: date, end_date: date) -> pd.DataFrame:
        start_str = date_to_string(start_date)
        end_str = date_to_string(end_date)
        
        records = self.db.get_records(
            start_date=start_str,
            end_date=end_str
        )
        
        if not records:
            return pd.DataFrame(columns=['date', '收入', '支出'])
        
        df = pd.DataFrame(records)
        df['date'] = pd.to_datetime(df['date'])
        
        daily = df.groupby(['date', 'type'])['amount'].sum().reset_index()
        daily_pivot = daily.pivot(index='date', columns='type', values='amount').fillna(0)
        
        for col in ['收入', '支出']:
            if col not in daily_pivot.columns:
                daily_pivot[col] = 0
        
        daily_pivot = daily_pivot.sort_index()
        
        return daily_pivot

    def get_preset_categories(self) -> Dict[str, List[str]]:
        return get_preset_categories()

    def get_categories_by_type(self, record_type: str) -> List[str]:
        return get_categories_by_type(record_type)

    def get_all_categories(self) -> List[str]:
        return get_all_categories()
