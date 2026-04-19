import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple

class Database:
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'account.db')
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                type TEXT NOT NULL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                note TEXT,
                date TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')
        
        cursor.execute('SELECT COUNT(*) FROM categories')
        if cursor.fetchone()[0] == 0:
            default_categories = [
                ('餐饮', '支出'),
                ('交通', '支出'),
                ('购物', '支出'),
                ('娱乐', '支出'),
                ('工资', '收入'),
                ('理财', '收入'),
                ('其他', '支出')
            ]
            cursor.executemany('INSERT INTO categories (name, type) VALUES (?, ?)', default_categories)
        
        conn.commit()
        conn.close()
    
    def add_transaction(self, trans_type: str, amount: float, category: str, note: str = '', date: str = None) -> int:
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO transactions (type, amount, category, note, date, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (trans_type, amount, category, note, date, created_at))
        trans_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return trans_id
    
    def update_transaction(self, trans_id: int, trans_type: str, amount: float, category: str, note: str = '', date: str = None) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE transactions 
            SET type=?, amount=?, category=?, note=?, date=?
            WHERE id=?
        ''', (trans_type, amount, category, note, date, trans_id))
        rows_affected = cursor.rowcount
        conn.commit()
        conn.close()
        return rows_affected > 0
    
    def delete_transaction(self, trans_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM transactions WHERE id=?', (trans_id,))
        rows_affected = cursor.rowcount
        conn.commit()
        conn.close()
        return rows_affected > 0
    
    def get_transaction_by_id(self, trans_id: int) -> Optional[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM transactions WHERE id=?', (trans_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_dict(row)
        return None
    
    def get_all_transactions(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM transactions ORDER BY date DESC, created_at DESC')
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_dict(row) for row in rows]
    
    def get_transactions_by_filter(self, start_date: str = None, end_date: str = None, 
                                    category: str = None, trans_type: str = None) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        query = 'SELECT * FROM transactions WHERE 1=1'
        params = []
        
        if start_date:
            query += ' AND date >= ?'
            params.append(start_date)
        
        if end_date:
            query += ' AND date <= ?'
            params.append(end_date)
        
        if category and category != '全部':
            query += ' AND category = ?'
            params.append(category)
        
        if trans_type and trans_type != '全部':
            query += ' AND type = ?'
            params.append(trans_type)
        
        query += ' ORDER BY date DESC, created_at DESC'
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_dict(row) for row in rows]
    
    def get_categories(self) -> List[Tuple[str, str]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT name, type FROM categories ORDER BY type, name')
        categories = cursor.fetchall()
        conn.close()
        return categories
    
    def get_expense_categories(self) -> List[str]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT name FROM categories WHERE type=? ORDER BY name', ('支出',))
        categories = [row[0] for row in cursor.fetchall()]
        conn.close()
        return categories
    
    def get_income_categories(self) -> List[str]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT name FROM categories WHERE type=? ORDER BY name', ('收入',))
        categories = [row[0] for row in cursor.fetchall()]
        conn.close()
        return categories
    
    def get_monthly_statistics(self, year: int, month: int) -> Dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        start_date = f'{year}-{month:02d}-01'
        if month == 12:
            end_date = f'{year + 1}-01-01'
        else:
            end_date = f'{year}-{month + 1:02d}-01'
        
        cursor.execute('''
            SELECT type, SUM(amount) as total, COUNT(*) as count
            FROM transactions 
            WHERE date >= ? AND date < ?
            GROUP BY type
        ''', (start_date, end_date))
        
        result = {'income': 0, 'expense': 0, 'income_count': 0, 'expense_count': 0}
        for row in cursor.fetchall():
            if row[0] == '收入':
                result['income'] = row[1]
                result['income_count'] = row[2]
            else:
                result['expense'] = row[1]
                result['expense_count'] = row[2]
        
        result['balance'] = result['income'] - result['expense']
        
        cursor.execute('''
            SELECT category, SUM(amount) as total
            FROM transactions 
            WHERE date >= ? AND date < ? AND type = ?
            GROUP BY category
            ORDER BY total DESC
        ''', (start_date, end_date, '支出'))
        
        result['expense_by_category'] = {row[0]: row[1] for row in cursor.fetchall()}
        
        cursor.execute('''
            SELECT category, SUM(amount) as total
            FROM transactions 
            WHERE date >= ? AND date < ? AND type = ?
            GROUP BY category
            ORDER BY total DESC
        ''', (start_date, end_date, '收入'))
        
        result['income_by_category'] = {row[0]: row[1] for row in cursor.fetchall()}
        
        conn.close()
        return result
    
    def _row_to_dict(self, row) -> Dict:
        return {
            'id': row[0],
            'type': row[1],
            'amount': row[2],
            'category': row[3],
            'note': row[4],
            'date': row[5],
            'created_at': row[6]
        }
