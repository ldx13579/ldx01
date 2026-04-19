import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from database import Database
import platform

if platform.system() == 'Windows':
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
elif platform.system() == 'Darwin':
    plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'PingFang SC']
else:
    plt.rcParams['font.sans-serif'] = ['SimHei', 'WenQuanYi Micro Hei']
plt.rcParams['axes.unicode_minus'] = False

class AccountApp:
    def __init__(self, root):
        self.root = root
        self.root.title("个人智能记账助手")
        self.root.geometry("900x650")
        self.root.resizable(True, True)
        
        self.db = Database()
        
        self.setup_styles()
        self.create_menu()
        self.create_notebook()
        
        self.refresh_transactions()
    
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TNotebook', background='#f0f0f0')
        style.configure('TFrame', background='#f0f0f0')
        style.configure('TLabelframe', background='#f0f0f0')
        style.configure('TLabelframe.Label', background='#f0f0f0', font=('Arial', 10, 'bold'))
    
    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="退出", command=self.root.quit)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self.show_about)
    
    def create_notebook(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(expand=True, fill='both', padx=5, pady=5)
        
        self.tab_add = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_add, text=" 记账 ")
        self.create_add_tab()
        
        self.tab_records = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_records, text=" 记录查询 ")
        self.create_records_tab()
        
        self_tab_statistics = ttk.Frame(self.notebook)
        self.notebook.add(self_tab_statistics, text=" 统计图表 ")
        self.create_statistics_tab(self_tab_statistics)
    
    def create_add_tab(self):
        main_frame = ttk.Frame(self.tab_add, padding=20)
        main_frame.pack(expand=True, fill='both')
        
        title_label = ttk.Label(main_frame, text="记账", font=('Arial', 16, 'bold'))
        title_label.pack(pady=(0, 20))
        
        form_frame = ttk.LabelFrame(main_frame, text="收入/支出", padding=15)
        form_frame.pack(expand=True, fill='both')
        
        ttk.Label(form_frame, text="类型：", font=('Arial', 11)).grid(row=0, column=0, sticky='w', pady=10)
        self.type_var = tk.StringVar(value='支出')
        type_frame = ttk.Frame(form_frame)
        type_frame.grid(row=0, column=1, sticky='w', pady=10)
        ttk.Radiobutton(type_frame, text='支出', variable=self.type_var, value='支出', 
                       command=self.update_categories).pack(side='left', padx=5)
        ttk.Radiobutton(type_frame, text='收入', variable=self.type_var, value='收入',
                       command=self.update_categories).pack(side='left', padx=5)
        
        ttk.Label(form_frame, text="金额：", font=('Arial', 11)).grid(row=1, column=0, sticky='w', pady=10)
        self.amount_var = tk.StringVar()
        amount_entry = ttk.Entry(form_frame, textvariable=self.amount_var, font=('Arial', 11), width=20)
        amount_entry.grid(row=1, column=1, sticky='w', pady=10)
        
        ttk.Label(form_frame, text="类别：", font=('Arial', 11)).grid(row=2, column=0, sticky='w', pady=10)
        self.category_var = tk.StringVar()
        self.category_combobox = ttk.Combobox(form_frame, textvariable=self.category_var, 
                                                font=('Arial', 11), width=18, state='readonly')
        self.category_combobox.grid(row=2, column=1, sticky='w', pady=10)
        self.update_categories()
        
        ttk.Label(form_frame, text="日期：", font=('Arial', 11)).grid(row=3, column=0, sticky='w', pady=10)
        self.date_entry = DateEntry(form_frame, font=('Arial', 11), width=18, 
                                     background='darkblue', foreground='white', borderwidth=2,
                                     date_pattern='yyyy-mm-dd')
        self.date_entry.grid(row=3, column=1, sticky='w', pady=10)
        
        ttk.Label(form_frame, text="备注：", font=('Arial', 11)).grid(row=4, column=0, sticky='w', pady=10)
        self.note_var = tk.StringVar()
        note_entry = ttk.Entry(form_frame, textvariable=self.note_var, font=('Arial', 11), width=30)
        note_entry.grid(row=4, column=1, sticky='w', pady=10)
        
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="保存记录", command=self.save_transaction, 
                   width=15).pack(side='left', padx=10)
        ttk.Button(button_frame, text="清空表单", command=self.clear_form, 
                   width=15).pack(side='left', padx=10)
    
    def update_categories(self):
        trans_type = self.type_var.get()
        if trans_type == '支出':
            categories = self.db.get_expense_categories()
        else:
            categories = self.db.get_income_categories()
        
        self.category_combobox['values'] = categories
        if categories:
            self.category_var.set(categories[0])
    
    def save_transaction(self):
        trans_type = self.type_var.get()
        amount_str = self.amount_var.get().strip()
        category = self.category_var.get()
        date = self.date_entry.get()
        note = self.note_var.get().strip()
        
        if not amount_str:
            messagebox.showerror("错误", "请输入金额！")
            return
        
        try:
            amount = float(amount_str)
            if amount < 0:
                raise ValueError("金额不能为负数")
            amount = round(amount, 2)
        except ValueError as e:
            messagebox.showerror("错误", f"金额格式不正确！请输入有效的非负数字。\n{e}")
            return
        
        if amount == 0:
            messagebox.showerror("错误", "金额不能为0！")
            return
        
        if not category:
            messagebox.showerror("错误", "请选择类别！")
            return
        
        try:
            self.db.add_transaction(trans_type, amount, category, note, date)
            messagebox.showinfo("成功", "记录已保存！")
            self.clear_form()
            self.refresh_transactions()
        except Exception as e:
            messagebox.showerror("错误", f"保存失败：{e}")
    
    def clear_form(self):
        self.amount_var.set("")
        self.note_var.set("")
        self.date_entry.set_date(datetime.now())
        self.update_categories()
    
    def create_records_tab(self):
        main_frame = ttk.Frame(self.tab_records, padding=10)
        main_frame.pack(expand=True, fill='both')
        
        filter_frame = ttk.LabelFrame(main_frame, text="筛选条件", padding=10)
        filter_frame.pack(fill='x', pady=5)
        
        ttk.Label(filter_frame, text="日期范围：").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.start_date = DateEntry(filter_frame, width=12, background='darkblue', 
                                     foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.start_date.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(filter_frame, text="至").grid(row=0, column=2, padx=5, pady=5)
        self.end_date = DateEntry(filter_frame, width=12, background='darkblue', 
                                   foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.end_date.grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Label(filter_frame, text="类型：").grid(row=0, column=4, sticky='w', padx=5, pady=5)
        self.filter_type_var = tk.StringVar(value='全部')
        type_combobox = ttk.Combobox(filter_frame, textvariable=self.filter_type_var, 
                                       values=['全部', '收入', '支出'], width=10, state='readonly')
        type_combobox.grid(row=0, column=5, padx=5, pady=5)
        
        ttk.Label(filter_frame, text="类别：").grid(row=0, column=6, sticky='w', padx=5, pady=5)
        self.filter_category_var = tk.StringVar(value='全部')
        all_categories = ['全部'] + [cat[0] for cat in self.db.get_categories()]
        self.category_filter_combobox = ttk.Combobox(filter_frame, textvariable=self.filter_category_var, 
                                                        values=all_categories, width=12, state='readonly')
        self.category_filter_combobox.grid(row=0, column=7, padx=5, pady=5)
        
        ttk.Button(filter_frame, text="查询", command=self.filter_transactions).grid(row=0, column=8, padx=10, pady=5)
        ttk.Button(filter_frame, text="重置", command=self.reset_filter).grid(row=0, column=9, padx=5, pady=5)
        
        stats_frame = ttk.Frame(main_frame)
        stats_frame.pack(fill='x', pady=5)
        
        self.summary_label = ttk.Label(stats_frame, text="", font=('Arial', 10))
        self.summary_label.pack(side='left')
        
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(expand=True, fill='both', pady=5)
        
        columns = ('id', 'type', 'amount', 'category', 'note', 'date', 'created_at')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', selectmode='extended')
        
        self.tree.heading('id', text='ID')
        self.tree.heading('type', text='类型')
        self.tree.heading('amount', text='金额')
        self.tree.heading('category', text='类别')
        self.tree.heading('note', text='备注')
        self.tree.heading('date', text='日期')
        self.tree.heading('created_at', text='创建时间')
        
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('type', width=60, anchor='center')
        self.tree.column('amount', width=80, anchor='e')
        self.tree.column('category', width=80, anchor='center')
        self.tree.column('note', width=150, anchor='w')
        self.tree.column('date', width=100, anchor='center')
        self.tree.column('created_at', width=140, anchor='center')
        
        scrollbar_y = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.tree.pack(side='left', expand=True, fill='both')
        scrollbar_y.pack(side='right', fill='y')
        
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=10)
        
        ttk.Button(button_frame, text="编辑选中", command=self.edit_transaction).pack(side='left', padx=5)
        ttk.Button(button_frame, text="删除选中", command=self.delete_transaction).pack(side='left', padx=5)
        ttk.Button(button_frame, text="刷新列表", command=self.refresh_transactions).pack(side='left', padx=5)
        
        self.tree.bind('<Double-1>', lambda e: self.edit_transaction())
    
    def filter_transactions(self):
        start_date = self.start_date.get()
        end_date = self.end_date.get()
        trans_type = self.filter_type_var.get()
        category = self.filter_category_var.get()
        
        transactions = self.db.get_transactions_by_filter(
            start_date=start_date,
            end_date=end_date,
            category=category,
            trans_type=trans_type
        )
        
        self.display_transactions(transactions)
    
    def reset_filter(self):
        self.filter_type_var.set('全部')
        self.filter_category_var.set('全部')
        self.start_date.set_date(datetime.now())
        self.end_date.set_date(datetime.now())
        self.refresh_transactions()
    
    def refresh_transactions(self):
        transactions = self.db.get_all_transactions()
        self.display_transactions(transactions)
    
    def display_transactions(self, transactions):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        total_income = 0
        total_expense = 0
        
        for trans in transactions:
            amount = trans['amount']
            if trans['type'] == '收入':
                total_income += amount
                tags = ('income',)
            else:
                total_expense += amount
                tags = ('expense',)
            
            self.tree.insert('', 'end', values=(
                trans['id'],
                trans['type'],
                f"{amount:.2f}",
                trans['category'],
                trans['note'] or '',
                trans['date'],
                trans['created_at']
            ), tags=tags)
        
        self.tree.tag_configure('income', foreground='green')
        self.tree.tag_configure('expense', foreground='red')
        
        balance = total_income - total_expense
        self.summary_label.config(
            text=f"收入: ¥{total_income:.2f} | 支出: ¥{total_expense:.2f} | 结余: ¥{balance:.2f}"
        )
    
    def edit_transaction(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要编辑的记录！")
            return
        
        item = self.tree.item(selected[0])
        values = item['values']
        trans_id = values[0]
        
        trans = self.db.get_transaction_by_id(trans_id)
        if not trans:
            messagebox.showerror("错误", "记录不存在！")
            return
        
        edit_window = tk.Toplevel(self.root)
        edit_window.title("编辑记录")
        edit_window.geometry("350x350")
        edit_window.resizable(False, False)
        edit_window.transient(self.root)
        edit_window.grab_set()
        
        frame = ttk.Frame(edit_window, padding=20)
        frame.pack(expand=True, fill='both')
        
        ttk.Label(frame, text="类型：", font=('Arial', 10)).grid(row=0, column=0, sticky='w', pady=8)
        edit_type_var = tk.StringVar(value=trans['type'])
        type_frame = ttk.Frame(frame)
        type_frame.grid(row=0, column=1, sticky='w', pady=8)
        ttk.Radiobutton(type_frame, text='支出', variable=edit_type_var, value='支出').pack(side='left', padx=5)
        ttk.Radiobutton(type_frame, text='收入', variable=edit_type_var, value='收入').pack(side='left', padx=5)
        
        ttk.Label(frame, text="金额：", font=('Arial', 10)).grid(row=1, column=0, sticky='w', pady=8)
        edit_amount_var = tk.StringVar(value=f"{trans['amount']:.2f}")
        ttk.Entry(frame, textvariable=edit_amount_var, font=('Arial', 10), width=20).grid(row=1, column=1, sticky='w', pady=8)
        
        ttk.Label(frame, text="类别：", font=('Arial', 10)).grid(row=2, column=0, sticky='w', pady=8)
        edit_category_var = tk.StringVar(value=trans['category'])
        all_categories = [cat[0] for cat in self.db.get_categories()]
        ttk.Combobox(frame, textvariable=edit_category_var, values=all_categories, 
                     width=18, state='readonly').grid(row=2, column=1, sticky='w', pady=8)
        
        ttk.Label(frame, text="日期：", font=('Arial', 10)).grid(row=3, column=0, sticky='w', pady=8)
        edit_date = DateEntry(frame, font=('Arial', 10), width=18, 
                              background='darkblue', foreground='white', borderwidth=2,
                              date_pattern='yyyy-mm-dd')
        edit_date.set_date(datetime.strptime(trans['date'], '%Y-%m-%d'))
        edit_date.grid(row=3, column=1, sticky='w', pady=8)
        
        ttk.Label(frame, text="备注：", font=('Arial', 10)).grid(row=4, column=0, sticky='w', pady=8)
        edit_note_var = tk.StringVar(value=trans['note'] or '')
        ttk.Entry(frame, textvariable=edit_note_var, font=('Arial', 10), width=25).grid(row=4, column=1, sticky='w', pady=8)
        
        def save_edit():
            try:
                amount = float(edit_amount_var.get().strip())
                if amount < 0:
                    raise ValueError("金额不能为负数")
                amount = round(amount, 2)
            except ValueError as e:
                messagebox.showerror("错误", f"金额格式不正确！{e}")
                return
            
            if amount == 0:
                messagebox.showerror("错误", "金额不能为0！")
                return
            
            self.db.update_transaction(
                trans_id,
                edit_type_var.get(),
                amount,
                edit_category_var.get(),
                edit_note_var.get(),
                edit_date.get()
            )
            messagebox.showinfo("成功", "记录已更新！")
            edit_window.destroy()
            self.refresh_transactions()
        
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=15)
        
        ttk.Button(button_frame, text="保存", command=save_edit, width=10).pack(side='left', padx=10)
        ttk.Button(button_frame, text="取消", command=edit_window.destroy, width=10).pack(side='left', padx=10)
    
    def delete_transaction(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要删除的记录！")
            return
        
        if messagebox.askyesno("确认删除", f"确定要删除选中的 {len(selected)} 条记录吗？"):
            for item in selected:
                values = self.tree.item(item)['values']
                trans_id = values[0]
                self.db.delete_transaction(trans_id)
            
            messagebox.showinfo("成功", "记录已删除！")
            self.refresh_transactions()
    
    def create_statistics_tab(self, parent):
        main_frame = ttk.Frame(parent, padding=10)
        main_frame.pack(expand=True, fill='both')
        
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill='x', pady=5)
        
        ttk.Label(control_frame, text="选择年月：", font=('Arial', 10)).pack(side='left', padx=5)
        
        current_year = datetime.now().year
        self.year_var = tk.StringVar(value=str(current_year))
        year_combobox = ttk.Combobox(control_frame, textvariable=self.year_var, 
                                       values=[str(y) for y in range(current_year - 5, current_year + 1)],
                                       width=8, state='readonly')
        year_combobox.pack(side='left', padx=5)
        
        current_month = datetime.now().month
        self.month_var = tk.StringVar(value=str(current_month))
        month_combobox = ttk.Combobox(control_frame, textvariable=self.month_var,
                                        values=[str(m) for m in range(1, 13)],
                                        width=6, state='readonly')
        month_combobox.pack(side='left', padx=5)
        
        ttk.Button(control_frame, text="查看统计", command=self.update_statistics).pack(side='left', padx=15)
        
        self.stats_text = tk.Text(main_frame, height=6, font=('Arial', 10), bg='#f8f8f8', relief='solid')
        self.stats_text.pack(fill='x', pady=10)
        
        self.fig = Figure(figsize=(8, 4), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=main_frame)
        self.canvas.get_tk_widget().pack(expand=True, fill='both', pady=10)
        
        self.update_statistics()
    
    def update_statistics(self):
        try:
            year = int(self.year_var.get())
            month = int(self.month_var.get())
        except ValueError:
            messagebox.showerror("错误", "请选择正确的年月！")
            return
        
        stats = self.db.get_monthly_statistics(year, month)
        
        self.stats_text.delete(1.0, tk.END)
        stats_info = f"【{year}年{month}月 统计报表】\n"
        stats_info += f"总收入：¥{stats['income']:.2f}  (共{stats['income_count']}笔)\n"
        stats_info += f"总支出：¥{stats['expense']:.2f}  (共{stats['expense_count']}笔)\n"
        stats_info += f"结余：¥{stats['balance']:.2f}\n"
        self.stats_text.insert(tk.END, stats_info)
        
        self.fig.clear()
        
        gs = self.fig.add_gridspec(1, 2, width_ratios=[1, 1])
        
        ax1 = self.fig.add_subplot(gs[0])
        expense_data = stats.get('expense_by_category', {})
        if expense_data:
            labels = list(expense_data.keys())
            sizes = list(expense_data.values())
            colors = plt.cm.Set3(range(len(labels)))
            ax1.pie(sizes, labels=labels, autopct='%1.1f%%', colors=colors, startangle=90)
            ax1.set_title('支出分类统计')
        else:
            ax1.text(0.5, 0.5, '暂无支出数据', ha='center', va='center', transform=ax1.transAxes)
            ax1.set_title('支出分类统计')
        
        ax2 = self.fig.add_subplot(gs[1])
        income_data = stats.get('income_by_category', {})
        if income_data:
            labels = list(income_data.keys())
            sizes = list(income_data.values())
            colors = plt.cm.Pastel2(range(len(labels)))
            ax2.pie(sizes, labels=labels, autopct='%1.1f%%', colors=colors, startangle=90)
            ax2.set_title('收入分类统计')
        else:
            ax2.text(0.5, 0.5, '暂无收入数据', ha='center', va='center', transform=ax2.transAxes)
            ax2.set_title('收入分类统计')
        
        self.fig.tight_layout()
        self.canvas.draw()
    
    def show_about(self):
        messagebox.showinfo("关于", "个人智能记账助手 v1.0\n\n基于Python + SQLite开发\n支持记账、查询、统计功能")

def main():
    root = tk.Tk()
    app = AccountApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
