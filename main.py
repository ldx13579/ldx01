import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta
from typing import Optional, Dict
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

from database import Database


class AccountingApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("个人智能记账助手")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        self.db = Database()
        self.categories = self.db.get_all_categories()
        
        self.selected_record_id: Optional[int] = None
        
        self._create_menu()
        self._create_main_frame()
        
        self._load_records()

    def _create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="添加记录", command=self._open_add_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="视图", menu=view_menu)
        view_menu.add_command(label="刷新记录", command=self._load_records)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self._show_about)

    def _create_main_frame(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(top_frame, text="个人智能记账助手", font=("Arial", 16, "bold")).pack(side=tk.LEFT)
        
        btn_frame = ttk.Frame(top_frame)
        btn_frame.pack(side=tk.RIGHT)
        
        ttk.Button(btn_frame, text="添加记录", command=self._open_add_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="编辑记录", command=self._open_edit_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除记录", command=self._delete_record).pack(side=tk.LEFT, padx=5)
        
        filter_frame = ttk.LabelFrame(main_frame, text="筛选条件", padding="10")
        filter_frame.pack(fill=tk.X, pady=(0, 10))
        
        filter_row1 = ttk.Frame(filter_frame)
        filter_row1.pack(fill=tk.X, pady=2)
        
        ttk.Label(filter_row1, text="开始日期:").pack(side=tk.LEFT)
        self.start_date_var = tk.StringVar()
        self.start_date_entry = ttk.Entry(filter_row1, textvariable=self.start_date_var, width=12)
        self.start_date_entry.pack(side=tk.LEFT, padx=(5, 15))
        
        ttk.Label(filter_row1, text="结束日期:").pack(side=tk.LEFT)
        self.end_date_var = tk.StringVar()
        self.end_date_entry = ttk.Entry(filter_row1, textvariable=self.end_date_var, width=12)
        self.end_date_entry.pack(side=tk.LEFT, padx=(5, 15))
        
        ttk.Label(filter_row1, text="类型:").pack(side=tk.LEFT)
        self.type_var = tk.StringVar(value="全部")
        type_combo = ttk.Combobox(filter_row1, textvariable=self.type_var, 
                                   values=["全部", "收入", "支出"], width=8, state="readonly")
        type_combo.pack(side=tk.LEFT, padx=(5, 15))
        
        ttk.Label(filter_row1, text="类别:").pack(side=tk.LEFT)
        self.category_var = tk.StringVar(value="全部")
        self.category_combo = ttk.Combobox(filter_row1, textvariable=self.category_var, 
                                            width=10, state="readonly")
        self.category_combo.pack(side=tk.LEFT, padx=(5, 15))
        
        ttk.Button(filter_row1, text="筛选", command=self._filter_records).pack(side=tk.LEFT, padx=5)
        ttk.Button(filter_row1, text="重置", command=self._reset_filter).pack(side=tk.LEFT, padx=5)
        
        self._update_category_combo()
        type_combo.bind("<<ComboboxSelected>>", self._on_type_changed)
        
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        records_tab = ttk.Frame(notebook, padding="5")
        notebook.add(records_tab, text="记账记录")
        
        self._create_records_tree(records_tab)
        
        stats_tab = ttk.Frame(notebook, padding="5")
        notebook.add(stats_tab, text="统计图表")
        
        self._create_stats_tab(stats_tab)
        
        summary_frame = ttk.LabelFrame(main_frame, text="本月汇总", padding="10")
        summary_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.summary_labels = {}
        summary_items = [("收入", "income"), ("支出", "expense"), ("结余", "balance")]
        for label_text, key in summary_items:
            frame = ttk.Frame(summary_frame)
            frame.pack(side=tk.LEFT, padx=20)
            ttk.Label(frame, text=f"{label_text}:", font=("Arial", 10)).pack(side=tk.LEFT)
            self.summary_labels[key] = ttk.Label(frame, text="¥0.00", font=("Arial", 12, "bold"))
            self.summary_labels[key].pack(side=tk.LEFT, padx=5)
        
        self._update_summary()

    def _create_records_tree(self, parent):
        columns = ("ID", "日期", "类型", "类别", "金额", "备注")
        self.tree = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        
        self.tree.heading("ID", text="ID")
        self.tree.heading("日期", text="日期")
        self.tree.heading("类型", text="类型")
        self.tree.heading("类别", text="类别")
        self.tree.heading("金额", text="金额")
        self.tree.heading("备注", text="备注")
        
        self.tree.column("ID", width=50, anchor=tk.CENTER)
        self.tree.column("日期", width=100, anchor=tk.CENTER)
        self.tree.column("类型", width=60, anchor=tk.CENTER)
        self.tree.column("类别", width=80, anchor=tk.CENTER)
        self.tree.column("金额", width=100, anchor=tk.E)
        self.tree.column("备注", width=200, anchor=tk.W)
        
        scrollbar_y = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(parent, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Double-1>", lambda e: self._open_edit_dialog())

    def _create_stats_tab(self, parent):
        control_frame = ttk.Frame(parent)
        control_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(control_frame, text="年份:").pack(side=tk.LEFT, padx=5)
        self.year_var = tk.StringVar(value=str(datetime.now().year))
        year_combo = ttk.Combobox(control_frame, textvariable=self.year_var, 
                                   values=[str(y) for y in range(datetime.now().year - 5, datetime.now().year + 1)],
                                   width=8, state="readonly")
        year_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(control_frame, text="月份:").pack(side=tk.LEFT, padx=5)
        self.month_var = tk.StringVar(value=str(datetime.now().month))
        month_combo = ttk.Combobox(control_frame, textvariable=self.month_var,
                                    values=[str(m) for m in range(1, 13)],
                                    width=5, state="readonly")
        month_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(control_frame, text="生成图表", command=self._generate_charts).pack(side=tk.LEFT, padx=20)
        
        self.chart_frame = ttk.Frame(parent)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, pady=10)

    def _update_category_combo(self, event=None):
        record_type = self.type_var.get()
        if record_type == "全部":
            all_categories = ["全部"] + self.categories['收入'] + self.categories['支出']
            all_categories = list(dict.fromkeys(all_categories))
            self.category_combo['values'] = all_categories
        else:
            self.category_combo['values'] = ["全部"] + self.categories.get(record_type, [])
        self.category_var.set("全部")

    def _on_type_changed(self, event=None):
        self._update_category_combo()

    def _load_records(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        records = self.db.get_records()
        
        for record in records:
            amount_str = f"¥{record['amount']:.2f}"
            self.tree.insert("", tk.END, values=(
                record['id'],
                record['date'],
                record['type'],
                record['category'],
                amount_str,
                record['note'] or ""
            ))
        
        self._update_summary()

    def _filter_records(self):
        start_date = self.start_date_var.get().strip() or None
        end_date = self.end_date_var.get().strip() or None
        
        if start_date and not self._validate_date(start_date):
            messagebox.showerror("错误", "开始日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        if end_date and not self._validate_date(end_date):
            messagebox.showerror("错误", "结束日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        record_type = self.type_var.get()
        if record_type == "全部":
            record_type = None
        
        category = self.category_var.get()
        if category == "全部":
            category = None
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        records = self.db.get_records(
            start_date=start_date,
            end_date=end_date,
            record_type=record_type,
            category=category
        )
        
        for record in records:
            amount_str = f"¥{record['amount']:.2f}"
            self.tree.insert("", tk.END, values=(
                record['id'],
                record['date'],
                record['type'],
                record['category'],
                amount_str,
                record['note'] or ""
            ))

    def _reset_filter(self):
        self.start_date_var.set("")
        self.end_date_var.set("")
        self.type_var.set("全部")
        self.category_var.set("全部")
        self._update_category_combo()
        self._load_records()

    def _validate_date(self, date_str: str) -> bool:
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return True
        except ValueError:
            return False

    def _on_tree_select(self, event):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            self.selected_record_id = item['values'][0]
        else:
            self.selected_record_id = None

    def _open_add_dialog(self):
        self._open_record_dialog("添加记录", None)

    def _open_edit_dialog(self):
        if self.selected_record_id is None:
            messagebox.showwarning("提示", "请先选择一条记录")
            return
        
        record = self.db.get_record(self.selected_record_id)
        if record is None:
            messagebox.showerror("错误", "记录不存在")
            return
        
        self._open_record_dialog("编辑记录", record)

    def _open_record_dialog(self, title: str, record: Optional[Dict]):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("350x350")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        frame = ttk.Frame(dialog, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="类型:").grid(row=0, column=0, sticky=tk.W, pady=5)
        type_var = tk.StringVar(value=record['type'] if record else "支出")
        type_combo = ttk.Combobox(frame, textvariable=type_var, 
                                   values=["收入", "支出"], width=15, state="readonly")
        type_combo.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(frame, text="金额:").grid(row=1, column=0, sticky=tk.W, pady=5)
        amount_var = tk.StringVar(value=f"{record['amount']:.2f}" if record else "")
        amount_entry = ttk.Entry(frame, textvariable=amount_var, width=18)
        amount_entry.grid(row=1, column=1, sticky=tk.W, pady=5)
        ttk.Label(frame, text="元").grid(row=1, column=2, sticky=tk.W, pady=5)
        
        ttk.Label(frame, text="类别:").grid(row=2, column=0, sticky=tk.W, pady=5)
        category_var = tk.StringVar(value=record['category'] if record else "")
        category_combo = ttk.Combobox(frame, textvariable=category_var, width=15, state="readonly")
        category_combo.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        def update_categories(*args):
            categories = self.categories.get(type_var.get(), [])
            category_combo['values'] = categories
            if category_var.get() not in categories and categories:
                category_var.set(categories[0])
        
        type_var.trace('w', update_categories)
        update_categories()
        
        ttk.Label(frame, text="日期:").grid(row=3, column=0, sticky=tk.W, pady=5)
        today = datetime.now().strftime('%Y-%m-%d')
        date_var = tk.StringVar(value=record['date'] if record else today)
        date_entry = ttk.Entry(frame, textvariable=date_var, width=18)
        date_entry.grid(row=3, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(frame, text="备注:").grid(row=4, column=0, sticky=tk.W, pady=5)
        note_var = tk.StringVar(value=record['note'] if record else "")
        note_entry = ttk.Entry(frame, textvariable=note_var, width=18)
        note_entry.grid(row=4, column=1, sticky=tk.W, pady=5)
        
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=5, column=0, columnspan=3, pady=20)
        
        def save_record():
            try:
                amount = float(amount_var.get())
                if amount < 0:
                    raise ValueError("金额不能为负数")
                amount = round(amount, 2)
            except ValueError as e:
                if "could not convert string to float" in str(e):
                    messagebox.showerror("错误", "请输入有效的金额数字")
                else:
                    messagebox.showerror("错误", str(e))
                return
            
            record_type = type_var.get()
            category = category_var.get()
            note = note_var.get()
            date = date_var.get()
            
            if not self._validate_date(date):
                messagebox.showerror("错误", "日期格式错误，请使用 YYYY-MM-DD 格式")
                return
            
            if not category:
                messagebox.showerror("错误", "请选择类别")
                return
            
            try:
                if record:
                    self.db.update_record(
                        record_id=record['id'],
                        record_type=record_type,
                        amount=amount,
                        category=category,
                        note=note,
                        date=date
                    )
                    messagebox.showinfo("成功", "记录更新成功！")
                else:
                    self.db.add_record(
                        record_type=record_type,
                        amount=amount,
                        category=category,
                        note=note,
                        date=date
                    )
                    messagebox.showinfo("成功", "记录添加成功！")
                
                dialog.destroy()
                self._load_records()
            except Exception as e:
                messagebox.showerror("错误", f"保存失败: {str(e)}")
        
        ttk.Button(btn_frame, text="保存", command=save_record).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=10)

    def _delete_record(self):
        if self.selected_record_id is None:
            messagebox.showwarning("提示", "请先选择一条记录")
            return
        
        if not messagebox.askyesno("确认", "确定要删除这条记录吗？"):
            return
        
        if self.db.delete_record(self.selected_record_id):
            messagebox.showinfo("成功", "记录删除成功！")
            self.selected_record_id = None
            self._load_records()
        else:
            messagebox.showerror("错误", "删除失败，记录可能不存在")

    def _update_summary(self):
        now = datetime.now()
        summary = self.db.get_monthly_summary(now.year, now.month)
        
        self.summary_labels['income'].config(text=f"¥{summary['收入']:.2f}")
        self.summary_labels['expense'].config(text=f"¥{summary['支出']:.2f}")
        
        balance = summary['结余']
        balance_text = f"¥{balance:.2f}"
        if balance >= 0:
            self.summary_labels['balance'].config(text=balance_text, foreground="green")
        else:
            self.summary_labels['balance'].config(text=balance_text, foreground="red")

    def _generate_charts(self):
        try:
            year = int(self.year_var.get())
            month = int(self.month_var.get())
        except ValueError:
            messagebox.showerror("错误", "请选择有效的年份和月份")
            return
        
        stats = self.db.get_statistics_by_category(year, month)
        
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        
        fig = Figure(figsize=(10, 8), dpi=100)
        
        ax1 = fig.add_subplot(2, 2, 1)
        income_data = stats['收入']
        if income_data:
            labels = list(income_data.keys())
            values = [d['total'] for d in income_data.values()]
            ax1.pie(values, labels=labels, autopct='%1.1f%%', startangle=90)
            ax1.set_title(f'{year}年{month}月 收入分类')
        else:
            ax1.text(0.5, 0.5, '暂无收入数据', ha='center', va='center')
            ax1.set_title(f'{year}年{month}月 收入分类')
        
        ax2 = fig.add_subplot(2, 2, 2)
        expense_data = stats['支出']
        if expense_data:
            labels = list(expense_data.keys())
            values = [d['total'] for d in expense_data.values()]
            ax2.pie(values, labels=labels, autopct='%1.1f%%', startangle=90)
            ax2.set_title(f'{year}年{month}月 支出分类')
        else:
            ax2.text(0.5, 0.5, '暂无支出数据', ha='center', va='center')
            ax2.set_title(f'{year}年{month}月 支出分类')
        
        ax3 = fig.add_subplot(2, 2, 3)
        if income_data:
            labels = list(income_data.keys())
            values = [d['total'] for d in income_data.values()]
            bars = ax3.bar(labels, values, color='#2ecc71')
            ax3.set_ylabel('金额 (元)')
            ax3.set_title(f'{year}年{month}月 收入统计')
            for bar in bars:
                height = bar.get_height()
                ax3.text(bar.get_x() + bar.get_width()/2., height,
                        f'¥{height:.2f}', ha='center', va='bottom')
            plt.setp(ax3.get_xticklabels(), rotation=45, ha='right')
        else:
            ax3.text(0.5, 0.5, '暂无收入数据', ha='center', va='center')
            ax3.set_title(f'{year}年{month}月 收入统计')
        
        ax4 = fig.add_subplot(2, 2, 4)
        if expense_data:
            labels = list(expense_data.keys())
            values = [d['total'] for d in expense_data.values()]
            bars = ax4.bar(labels, values, color='#e74c3c')
            ax4.set_ylabel('金额 (元)')
            ax4.set_title(f'{year}年{month}月 支出统计')
            for bar in bars:
                height = bar.get_height()
                ax4.text(bar.get_x() + bar.get_width()/2., height,
                        f'¥{height:.2f}', ha='center', va='bottom')
            plt.setp(ax4.get_xticklabels(), rotation=45, ha='right')
        else:
            ax4.text(0.5, 0.5, '暂无支出数据', ha='center', va='center')
            ax4.set_title(f'{year}年{month}月 支出统计')
        
        fig.tight_layout()
        
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _show_about(self):
        messagebox.showinfo("关于", "个人智能记账助手 v1.0\n\n"
                            "功能:\n"
                            "- 记录收入和支出\n"
                            "- 按类别统计月度收支\n"
                            "- 可视化图表展示\n"
                            "- 支持按日期和类别筛选\n\n"
                            "数据存储: SQLite本地数据库")


def main():
    root = tk.Tk()
    app = AccountingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
