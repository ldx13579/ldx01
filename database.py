import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional


DB_PATH = os.path.join(os.path.dirname(__file__), 'account.db')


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
