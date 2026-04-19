import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple

DB_PATH = os.path.join(os.path.dirname(__file__), 'account.db')

PRESET_CATEGORIES = {
    '支出': ['餐饮', '交通', '购物', '娱乐', '其他'],
    '收入': ['工资', '理财', '其他']
}


class Database:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_database()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_database(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                note TEXT DEFAULT '',
                date TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_date ON records(date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_type ON records(type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_category ON records(category)')
        
        conn.commit()
        conn.close()

    def add_record(self, record_type: str, amount: float, category: str, 
                   note: str = '', date: str = None) -> int:
        if amount < 0:
            raise ValueError("金额不能为负数")
        
        amount = round(amount, 2)
        
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO records (type, amount, category, note, date)
            VALUES (?, ?, ?, ?, ?)
        ''', (record_type, amount, category, note, date))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id

    def update_record(self, record_id: int, record_type: str, amount: float, 
                      category: str, note: str, date: str) -> bool:
        if amount < 0:
            raise ValueError("金额不能为负数")
        
        amount = round(amount, 2)
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE records 
            SET type = ?, amount = ?, category = ?, note = ?, date = ?
            WHERE id = ?
        ''', (record_type, amount, category, note, date, record_id))
        
        affected = cursor.rowcount > 0
        conn.commit()
        conn.close()
        
        return affected

    def delete_record(self, record_id: int) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM records WHERE id = ?', (record_id,))
        affected = cursor.rowcount > 0
        
        conn.commit()
        conn.close()
        
        return affected

    def get_record(self, record_id: int) -> Optional[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM records WHERE id = ?', (record_id,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            return dict(row)
        return None

    def get_records(self, start_date: str = None, end_date: str = None,
                    record_type: str = None, category: str = None) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = 'SELECT * FROM records WHERE 1=1'
        params = []
        
        if start_date:
            query += ' AND date >= ?'
            params.append(start_date)
        
        if end_date:
            query += ' AND date <= ?'
            params.append(end_date)
        
        if record_type:
            query += ' AND type = ?'
            params.append(record_type)
        
        if category:
            query += ' AND category = ?'
            params.append(category)
        
        query += ' ORDER BY date DESC, created_at DESC'
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        conn.close()
        
        return [dict(row) for row in rows]

    def get_statistics_by_category(self, year: int, month: int) -> Dict[str, Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        start_date = f'{year}-{month:02d}-01'
        if month == 12:
            end_date = f'{year + 1}-01-01'
        else:
            end_date = f'{year}-{month + 1:02d}-01'
        
        cursor.execute('''
            SELECT type, category, SUM(amount) as total, COUNT(*) as count
            FROM records 
            WHERE date >= ? AND date < ?
            GROUP BY type, category
            ORDER BY type, total DESC
        ''', (start_date, end_date))
        
        rows = cursor.fetchall()
        conn.close()
        
        stats = {
            '支出': {},
            '收入': {}
        }
        
        for row in rows:
            record_type = row['type']
            category = row['category']
            stats[record_type][category] = {
                'total': round(row['total'], 2),
                'count': row['count']
            }
        
        return stats

    def get_monthly_summary(self, year: int, month: int) -> Dict:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        start_date = f'{year}-{month:02d}-01'
        if month == 12:
            end_date = f'{year + 1}-01-01'
        else:
            end_date = f'{year}-{month + 1:02d}-01'
        
        cursor.execute('''
            SELECT type, SUM(amount) as total
            FROM records 
            WHERE date >= ? AND date < ?
            GROUP BY type
        ''', (start_date, end_date))
        
        rows = cursor.fetchall()
        conn.close()
        
        summary = {
            '收入': 0.0,
            '支出': 0.0,
            '结余': 0.0
        }
        
        for row in rows:
            summary[row['type']] = round(row['total'], 2)
        
        summary['结余'] = round(summary['收入'] - summary['支出'], 2)
        
        return summary

    def get_all_categories(self) -> Dict[str, List[str]]:
        return PRESET_CATEGORIES

    def get_distinct_dates(self) -> List[str]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT DISTINCT date FROM records ORDER BY date DESC')
        rows = cursor.fetchall()
        
        conn.close()
        
        return [row['date'] for row in rows]
