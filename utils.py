from datetime import datetime, date
from typing import Optional, Tuple
import re


def format_amount(amount: float, record_type: str) -> str:
    if record_type == '收入':
        return f"+¥{amount:,.2f}"
    else:
        return f"-¥{amount:,.2f}"


def format_amount_display(amount: float, record_type: str) -> Tuple[str, str]:
    if record_type == '收入':
        return f"+¥{amount:,.2f}", "#28a745"
    else:
        return f"-¥{amount:,.2f}", "#dc3545"


def validate_amount(amount_str: str) -> Tuple[bool, Optional[float]]:
    try:
        amount = float(amount_str)
        if amount < 0:
            return False, None
        return True, round(amount, 2)
    except ValueError:
        return False, None


def validate_date(date_str: str) -> bool:
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False


def date_to_string(d: date) -> str:
    return d.strftime('%Y-%m-%d')


def string_to_date(date_str: str) -> date:
    return datetime.strptime(date_str, '%Y-%m-%d').date()


def get_month_start(year: int, month: int) -> date:
    return date(year, month, 1)


def get_month_end(year: int, month: int) -> date:
    if month == 12:
        return date(year + 1, 1, 1)
    return date(year, month + 1, 1)


def get_date_range_display(start_date: date, end_date: date) -> str:
    return f"{start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}"


def parse_date_range(date_range_str: str) -> Tuple[Optional[date], Optional[date]]:
    try:
        parts = date_range_str.split(' 至 ')
        if len(parts) == 2:
            start = string_to_date(parts[0])
            end = string_to_date(parts[1])
            return start, end
    except:
        pass
    return None, None


def get_preset_categories() -> dict:
    return {
        '支出': ['餐饮', '交通', '购物', '娱乐', '其他'],
        '收入': ['工资', '理财', '其他']
    }


def get_categories_by_type(record_type: str) -> list:
    categories = get_preset_categories()
    return categories.get(record_type, [])


def get_all_categories() -> list:
    categories = get_preset_categories()
    all_cats = []
    for cats in categories.values():
        all_cats.extend(cats)
    return list(dict.fromkeys(all_cats))


def paginate_list(items: list, page: int, page_size: int) -> Tuple[list, int, int]:
    total_items = len(items)
    total_pages = (total_items + page_size - 1) // page_size if total_items > 0 else 1
    page = max(1, min(page, total_pages))
    
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    
    paginated_items = items[start_idx:end_idx]
    
    return paginated_items, total_pages, total_items
