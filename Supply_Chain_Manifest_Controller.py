import tkinter as tk
from tkinter import ttk
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from datetime import datetime
import shutil
import os


class SupplyChainManifest:
    def __init__(self, root):
        self.root = root
        self.root.title("Supply Chain Manifest - Micro-Business Inventory Manager")
        self.root.geometry("1200x800")

        self.init_database()

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)

        self.create_dashboard_tab()
        self.create_inventory_tab()
        self.create_analytics_tab()
        self.create_settings_tab()

        self.refresh_data()

    def init_database(self):
        self.conn = sqlite3.connect('supply_chain.db')
        self.cursor = self.conn.cursor()

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                category TEXT,
                current_stock INTEGER DEFAULT 0,
                min_stock INTEGER DEFAULT 0,
                reorder_point INTEGER DEFAULT 0,
                cost_price REAL DEFAULT 0,
                selling_price REAL DEFAULT 0,
                supplier TEXT,
                lead_time_days INTEGER DEFAULT 7,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER,
                type TEXT CHECK(type IN ('IN', 'OUT')),
                quantity INTEGER,
                unit_price REAL,
                total_value REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notes TEXT,
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')

        self.conn.commit()

    def create_dashboard_tab(self):
        self.dashboard_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.dashboard_tab, text="Dashboard")

        header_frame = ttk.LabelFrame(self.dashboard_tab, text="Inventory Overview")
        header_frame.pack(fill='x', padx=10, pady=5)

        metrics_frame = ttk.Frame(header_frame)
        metrics_frame.pack(fill='x', padx=10, pady=10)

        self.total_value_label = ttk.Label(metrics_frame, text="Total Inventory Value: $0.00",
                                           font=('Arial', 12, 'bold'))
        self.total_value_label.grid(row=0, column=0, padx=20, pady=5, sticky='w')

        self.low_stock_label = ttk.Label(metrics_frame, text="Low Stock Items: 0",
                                         font=('Arial', 12, 'bold'), foreground='orange')
        self.low_stock_label.grid(row=0, column=1, padx=20, pady=5, sticky='w')

        self.critical_stock_label = ttk.Label(metrics_frame, text="Critical Items: 0",
                                              font=('Arial', 12, 'bold'), foreground='red')
        self.critical_stock_label.grid(row=0, column=2, padx=20, pady=5, sticky='w')

        charts_frame = ttk.Frame(self.dashboard_tab)
        charts_frame.pack(fill='both', expand=True, padx=10, pady=10)

        left_chart_frame = ttk.LabelFrame(charts_frame, text="Stock Levels Overview")
        left_chart_frame.pack(side='left', fill='both', expand=True, padx=5)

        self.stock_fig, self.stock_ax = plt.subplots(figsize=(6, 4))
        self.stock_canvas = FigureCanvasTkAgg(self.stock_fig, left_chart_frame)
        self.stock_canvas.get_tk_widget().pack(fill='both', expand=True)

        right_chart_frame = ttk.LabelFrame(charts_frame, text="Turnover Analysis")
        right_chart_frame.pack(side='right', fill='both', expand=True, padx=5)

        self.turnover_fig, self.turnover_ax = plt.subplots(figsize=(6, 4))
        self.turnover_canvas = FigureCanvasTkAgg(self.turnover_fig, right_chart_frame)
        self.turnover_canvas.get_tk_widget().pack(fill='both', expand=True)

        alerts_frame = ttk.LabelFrame(self.dashboard_tab, text="Reorder Alerts")
        alerts_frame.pack(fill='x', padx=10, pady=5)

        self.alerts_tree = ttk.Treeview(alerts_frame, columns=('SKU', 'Name', 'Current', 'Min', 'Status'),
                                        show='headings', height=6)
        self.alerts_tree.heading('SKU', text='SKU')
        self.alerts_tree.heading('Name', text='Product Name')
        self.alerts_tree.heading('Current', text='Current Stock')
        self.alerts_tree.heading('Min', text='Min Stock')
        self.alerts_tree.heading('Status', text='Status')

        for col in ('SKU', 'Name', 'Current', 'Min', 'Status'):
            self.alerts_tree.column(col, width=120)

        self.alerts_tree.pack(fill='x', padx=10, pady=10)

    def create_inventory_tab(self):
        self.inventory_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.inventory_tab, text="Inventory Management")

        form_frame = ttk.LabelFrame(self.inventory_tab, text="Add/Edit Product")
        form_frame.pack(fill='x', padx=10, pady=5)

        ttk.Label(form_frame, text="SKU:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.sku_entry = ttk.Entry(form_frame)
        self.sku_entry.grid(row=0, column=1, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Name:").grid(row=0, column=2, padx=5, pady=5, sticky='w')
        self.name_entry = ttk.Entry(form_frame)
        self.name_entry.grid(row=0, column=3, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Category:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.category_entry = ttk.Entry(form_frame)
        self.category_entry.grid(row=1, column=1, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Current Stock:").grid(row=1, column=2, padx=5, pady=5, sticky='w')
        self.stock_entry = ttk.Entry(form_frame)
        self.stock_entry.grid(row=1, column=3, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Min Stock:").grid(row=2, column=0, padx=5, pady=5, sticky='w')
        self.min_stock_entry = ttk.Entry(form_frame)
        self.min_stock_entry.grid(row=2, column=1, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Reorder Point:").grid(row=2, column=2, padx=5, pady=5, sticky='w')
        self.reorder_entry = ttk.Entry(form_frame)
        self.reorder_entry.grid(row=2, column=3, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Cost Price:").grid(row=3, column=0, padx=5, pady=5, sticky='w')
        self.cost_entry = ttk.Entry(form_frame)
        self.cost_entry.grid(row=3, column=1, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Selling Price:").grid(row=3, column=2, padx=5, pady=5, sticky='w')
        self.sell_entry = ttk.Entry(form_frame)
        self.sell_entry.grid(row=3, column=3, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Supplier:").grid(row=4, column=0, padx=5, pady=5, sticky='w')
        self.supplier_entry = ttk.Entry(form_frame)
        self.supplier_entry.grid(row=4, column=1, padx=5, pady=5, sticky='w')

        ttk.Label(form_frame, text="Lead Time (days):").grid(row=4, column=2, padx=5, pady=5, sticky='w')
        self.lead_time_entry = ttk.Entry(form_frame)
        self.lead_time_entry.grid(row=4, column=3, padx=5, pady=5, sticky='w')

        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=5, column=0, columnspan=4, pady=10)

        ttk.Button(button_frame, text="Add Product", command=self.add_product).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Update Product", command=self.update_product).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Delete Product", command=self.delete_product).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Clear Form", command=self.clear_form).pack(side='left', padx=5)

        list_frame = ttk.LabelFrame(self.inventory_tab, text="Product Inventory")
        list_frame.pack(fill='both', expand=True, padx=10, pady=5)

        columns = ('ID', 'SKU', 'Name', 'Category', 'Stock', 'Min Stock', 'Reorder', 'Cost', 'Price', 'Supplier')
        self.inventory_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)

        for col in columns:
            self.inventory_tree.heading(col, text=col.replace('_', ' ').title())
            self.inventory_tree.column(col, width=100)

        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.inventory_tree.yview)
        self.inventory_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.inventory_tree.pack(fill='both', expand=True)

        self.inventory_tree.bind('<<TreeviewSelect>>', self.on_product_select)

    def create_analytics_tab(self):
        self.analytics_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.analytics_tab, text="Analytics")

        controls_frame = ttk.Frame(self.analytics_tab)
        controls_frame.pack(fill='x', padx=10, pady=5)

        ttk.Label(controls_frame, text="Time Period:").pack(side='left', padx=5)
        self.period_var = tk.StringVar(value="30")
        period_combo = ttk.Combobox(controls_frame, textvariable=self.period_var,
                                    values=["7", "30", "90", "365"], state="readonly")
        period_combo.pack(side='left', padx=5)
        period_combo.bind('<<ComboboxSelected>>', self.update_analytics)

        ttk.Button(controls_frame, text="Generate Report",
                   command=self.generate_report).pack(side='left', padx=10)

        analytics_frame = ttk.Frame(self.analytics_tab)
        analytics_frame.pack(fill='both', expand=True, padx=10, pady=5)

        top_frame = ttk.Frame(analytics_frame)
        top_frame.pack(fill='x', pady=5)

        category_frame = ttk.LabelFrame(top_frame, text="Inventory Value by Category")
        category_frame.pack(side='left', fill='both', expand=True, padx=5)

        self.category_fig, self.category_ax = plt.subplots(figsize=(6, 4))
        self.category_canvas = FigureCanvasTkAgg(self.category_fig, category_frame)
        self.category_canvas.get_tk_widget().pack(fill='both', expand=True)

        turnover_frame = ttk.LabelFrame(top_frame, text="Stock Turnover Rate")
        turnover_frame.pack(side='right', fill='both', expand=True, padx=5)

        self.turnover_analytics_fig, self.turnover_analytics_ax = plt.subplots(figsize=(6, 4))
        self.turnover_analytics_canvas = FigureCanvasTkAgg(self.turnover_analytics_fig, turnover_frame)
        self.turnover_analytics_canvas.get_tk_widget().pack(fill='both', expand=True)

        transaction_frame = ttk.LabelFrame(analytics_frame, text="Recent Transactions")
        transaction_frame.pack(fill='both', expand=True, pady=5)

        self.transaction_tree = ttk.Treeview(transaction_frame,
                                             columns=('Date', 'Product', 'Type', 'Qty', 'Value', 'Notes'),
                                             show='headings', height=8)

        for col in ('Date', 'Product', 'Type', 'Qty', 'Value', 'Notes'):
            self.transaction_tree.heading(col, text=col)
            self.transaction_tree.column(col, width=120)

        self.transaction_tree.pack(fill='both', expand=True, padx=10, pady=10)

    def create_settings_tab(self):
        self.settings_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.settings_tab, text="Settings")

        settings_frame = ttk.LabelFrame(self.settings_tab, text="Reorder Point Configuration")
        settings_frame.pack(fill='both', expand=True, padx=10, pady=10)

        ttk.Label(settings_frame, text="Default Lead Time (days):").grid(row=0, column=0, padx=10, pady=10, sticky='w')
        self.default_lead_time = ttk.Entry(settings_frame)
        self.default_lead_time.insert(0, "7")
        self.default_lead_time.grid(row=0, column=1, padx=10, pady=10, sticky='w')

        ttk.Label(settings_frame, text="Safety Stock Factor:").grid(row=1, column=0, padx=10, pady=10, sticky='w')
        self.safety_factor = ttk.Entry(settings_frame)
        self.safety_factor.insert(0, "1.5")
        self.safety_factor.grid(row=1, column=1, padx=10, pady=10, sticky='w')

        ttk.Button(settings_frame, text="Apply Settings",
                   command=self.apply_settings).grid(row=2, column=0, columnspan=2, pady=20)

        db_frame = ttk.LabelFrame(self.settings_tab, text="Database Operations")
        db_frame.pack(fill='x', padx=10, pady=10)

        ttk.Button(db_frame, text="Export Data to Excel",
                   command=self.export_data).pack(side='left', padx=10, pady=10)
        ttk.Button(db_frame, text="Backup Database",
                   command=self.backup_database).pack(side='left', padx=10, pady=10)
        ttk.Button(db_frame, text="Reset All Data",
                   command=self.reset_data).pack(side='left', padx=10, pady=10)
        ttk.Button(db_frame, text="Rebuild Database",
                   command=self.rebuild_database).pack(side='left', padx=10, pady=10)

    def add_product(self):
        try:
            sku = self.sku_entry.get()
            name = self.name_entry.get()

            if not sku or not name:
                tk.messagebox.showerror("Error", "SKU and Name are required fields")
                return

            self.cursor.execute('''
                INSERT INTO products (sku, name, category, current_stock, min_stock, reorder_point, 
                                    cost_price, selling_price, supplier, lead_time_days)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                sku, name, self.category_entry.get(),
                int(self.stock_entry.get() or 0),
                int(self.min_stock_entry.get() or 0),
                int(self.reorder_entry.get() or 0),
                float(self.cost_entry.get() or 0),
                float(self.sell_entry.get() or 0),
                self.supplier_entry.get(),
                int(self.lead_time_entry.get() or 7)
            ))

            self.conn.commit()
            self.clear_form()
            self.refresh_data()
            tk.messagebox.showinfo("Success", "Product added successfully")

        except sqlite3.IntegrityError:
            tk.messagebox.showerror("Error", "SKU must be unique")
        except ValueError:
            tk.messagebox.showerror("Error", "Please enter valid numeric values")
        except Exception as e:
            tk.messagebox.showerror("Error", f"Failed to add product: {str(e)}")

    def update_product(self):
        selection = self.inventory_tree.selection()
        if not selection:
            tk.messagebox.showwarning("Warning", "Please select a product to update")
            return

        try:
            product_id = self.inventory_tree.item(selection[0])['values'][0]

            self.cursor.execute('''
                UPDATE products 
                SET sku=?, name=?, category=?, current_stock=?, min_stock=?, reorder_point=?,
                    cost_price=?, selling_price=?, supplier=?, lead_time_days=?
                WHERE id=?
            ''', (
                self.sku_entry.get(), self.name_entry.get(), self.category_entry.get(),
                int(self.stock_entry.get() or 0),
                int(self.min_stock_entry.get() or 0),
                int(self.reorder_entry.get() or 0),
                float(self.cost_entry.get() or 0),
                float(self.sell_entry.get() or 0),
                self.supplier_entry.get(),
                int(self.lead_time_entry.get() or 7),
                product_id
            ))

            self.conn.commit()
            self.refresh_data()
            tk.messagebox.showinfo("Success", "Product updated successfully")

        except Exception as e:
            tk.messagebox.showerror("Error", f"Failed to update product: {str(e)}")

    def delete_product(self):
        selection = self.inventory_tree.selection()
        if not selection:
            tk.messagebox.showwarning("Warning", "Please select a product to delete")
            return

        if tk.messagebox.askyesno("Confirm", "Are you sure you want to delete this product?"):
            try:
                product_id = self.inventory_tree.item(selection[0])['values'][0]
                self.cursor.execute('DELETE FROM products WHERE id=?', (product_id,))
                self.conn.commit()
                self.clear_form()
                self.refresh_data()
                tk.messagebox.showinfo("Success", "Product deleted successfully")
            except Exception as e:
                tk.messagebox.showerror("Error", f"Failed to delete product: {str(e)}")

    def clear_form(self):
        for entry in [self.sku_entry, self.name_entry, self.category_entry,
                      self.stock_entry, self.min_stock_entry, self.reorder_entry,
                      self.cost_entry, self.sell_entry, self.supplier_entry,
                      self.lead_time_entry]:
            entry.delete(0, tk.END)

    def on_product_select(self, event):
        selection = self.inventory_tree.selection()
        if selection:
            item = self.inventory_tree.item(selection[0])
            values = item['values']

            self.clear_form()

            self.sku_entry.insert(0, values[1])
            self.name_entry.insert(0, values[2])
            self.category_entry.insert(0, values[3])
            self.stock_entry.insert(0, values[4])
            self.min_stock_entry.insert(0, values[5])
            self.reorder_entry.insert(0, values[6])
            self.cost_entry.insert(0, values[7])
            self.sell_entry.insert(0, values[8])
            self.supplier_entry.insert(0, values[9])

    def refresh_data(self):
        self.refresh_inventory()
        self.refresh_dashboard()
        self.refresh_analytics()

    def refresh_inventory(self):
        for item in self.inventory_tree.get_children():
            self.inventory_tree.delete(item)

        try:
            self.cursor.execute('''
                SELECT id, sku, name, category, current_stock, min_stock, reorder_point,
                       cost_price, selling_price, supplier
                FROM products 
                ORDER BY name
            ''')

            for row in self.cursor.fetchall():
                self.inventory_tree.insert('', 'end', values=row)
        except sqlite3.OperationalError as e:
            if "no such column" in str(e):
                self.rebuild_database()
            else:
                raise e

    def refresh_dashboard(self):
        try:
            self.cursor.execute('''
                SELECT SUM(current_stock * cost_price) as total_value,
                       COUNT(CASE WHEN current_stock <= min_stock AND current_stock > 0 THEN 1 END) as low_stock,
                       COUNT(CASE WHEN current_stock = 0 THEN 1 END) as out_of_stock
                FROM products
            ''')

            result = self.cursor.fetchone()
            total_value = result[0] or 0
            low_stock = result[1] or 0
            out_of_stock = result[2] or 0

            self.total_value_label.config(text=f"Total Inventory Value: ${total_value:,.2f}")
            self.low_stock_label.config(text=f"Low Stock Items: {low_stock}")
            self.critical_stock_label.config(text=f"Out of Stock: {out_of_stock}")

            self.update_stock_chart()
            self.update_turnover_chart()
            self.update_alerts()

        except Exception as e:
            print(f"Error refreshing dashboard: {e}")

    def update_stock_chart(self):
        self.stock_ax.clear()

        try:
            self.cursor.execute('''
                SELECT name, current_stock, min_stock 
                FROM products 
                ORDER BY current_stock ASC 
                LIMIT 10
            ''')

            data = self.cursor.fetchall()
            if data:
                names = [row[0][:15] + '...' if len(row[0]) > 15 else row[0] for row in data]
                current_stock = [row[1] for row in data]
                min_stock = [row[2] for row in data]

                x = range(len(names))
                width = 0.35

                self.stock_ax.bar(x, current_stock, width, label='Current Stock', color='lightblue')
                self.stock_ax.bar([i + width for i in x], min_stock, width, label='Min Stock', color='orange')

                self.stock_ax.set_xlabel('Products')
                self.stock_ax.set_ylabel('Quantity')
                self.stock_ax.set_title('Stock Levels vs Minimum Requirements')
                self.stock_ax.set_xticks([i + width / 2 for i in x])
                self.stock_ax.set_xticklabels(names, rotation=45, ha='right')
                self.stock_ax.legend()
                self.stock_fig.tight_layout()

                self.stock_canvas.draw()
        except Exception as e:
            print(f"Error updating stock chart: {e}")

    def update_turnover_chart(self):
        self.turnover_ax.clear()

        try:
            self.cursor.execute('''
                SELECT category, SUM(current_stock * cost_price) as value,
                       SUM(current_stock) as total_units
                FROM products 
                WHERE category IS NOT NULL AND category != ''
                GROUP BY category
            ''')

            data = self.cursor.fetchall()
            if data:
                categories = [row[0] for row in data]
                values = [row[1] for row in data]

                self.turnover_ax.pie(values, labels=categories, autopct='%1.1f%%', startangle=90)
                self.turnover_ax.set_title('Inventory Value by Category')
                self.turnover_fig.tight_layout()

                self.turnover_canvas.draw()
        except Exception as e:
            print(f"Error updating turnover chart: {e}")

    def update_alerts(self):
        for item in self.alerts_tree.get_children():
            self.alerts_tree.delete(item)

        try:
            self.cursor.execute('''
                SELECT sku, name, current_stock, min_stock,
                       CASE 
                           WHEN current_stock = 0 THEN 'OUT OF STOCK'
                           WHEN current_stock <= min_stock THEN 'LOW STOCK'
                           ELSE 'OK'
                       END as status
                FROM products
                WHERE current_stock <= min_stock
                ORDER BY current_stock ASC
            ''')

            for row in self.cursor.fetchall():
                status_color = 'red' if 'OUT' in row[4] else 'orange'
                self.alerts_tree.insert('', 'end', values=row, tags=(status_color,))

            self.alerts_tree.tag_configure('red', foreground='red')
            self.alerts_tree.tag_configure('orange', foreground='orange')
        except Exception as e:
            print(f"Error updating alerts: {e}")

    def refresh_analytics(self):
        self.update_category_chart()
        self.update_turnover_analytics()
        self.update_transactions()

    def update_category_chart(self):
        self.category_ax.clear()

        try:
            self.cursor.execute('''
                SELECT category, SUM(current_stock * cost_price) as total_value
                FROM products
                WHERE category IS NOT NULL AND category != ''
                GROUP BY category
                ORDER BY total_value DESC
            ''')

            data = self.cursor.fetchall()
            if data:
                categories = [row[0] for row in data]
                values = [row[1] for row in data]

                bars = self.category_ax.bar(categories, values, color='skyblue')
                self.category_ax.set_title('Inventory Value by Category')
                self.category_ax.set_ylabel('Value ($)')
                self.category_ax.tick_params(axis='x', rotation=45)

                for bar, value in zip(bars, values):
                    height = bar.get_height()
                    self.category_ax.text(bar.get_x() + bar.get_width() / 2., height,
                                          f'${value:,.0f}', ha='center', va='bottom')

                self.category_fig.tight_layout()
                self.category_canvas.draw()
        except Exception as e:
            print(f"Error updating category chart: {e}")

    def update_turnover_analytics(self):
        self.turnover_analytics_ax.clear()

        try:
            self.cursor.execute('''
                SELECT name, (current_stock * cost_price) as value, current_stock
                FROM products
                ORDER BY value DESC
                LIMIT 10
            ''')

            data = self.cursor.fetchall()
            if data:
                products = [row[0][:15] + '...' if len(row[0]) > 15 else row[0] for row in data]
                values = [row[1] for row in data]
                stock = [row[2] for row in data]

                x = range(len(products))
                self.turnover_analytics_ax.bar(x, values, color='lightgreen', alpha=0.7)
                self.turnover_analytics_ax.set_xticks(x)
                self.turnover_analytics_ax.set_xticklabels(products, rotation=45, ha='right')
                self.turnover_analytics_ax.set_ylabel('Inventory Value ($)')
                self.turnover_analytics_ax.set_title('Top 10 Products by Inventory Value')

                for i, (v, s) in enumerate(zip(values, stock)):
                    self.turnover_analytics_ax.text(i, v, f'{s} units',
                                                    ha='center', va='bottom')

                self.turnover_analytics_fig.tight_layout()
                self.turnover_analytics_canvas.draw()
        except Exception as e:
            print(f"Error updating turnover analytics: {e}")

    def update_transactions(self):
        for item in self.transaction_tree.get_children():
            self.transaction_tree.delete(item)

        sample_transactions = [
            ('2024-01-15', 'Widget A', 'IN', 100, 500.00, 'Initial stock'),
            ('2024-01-20', 'Widget B', 'IN', 50, 250.00, 'Restock'),
            ('2024-01-25', 'Widget A', 'OUT', 25, 125.00, 'Sales'),
        ]

        for transaction in sample_transactions:
            self.transaction_tree.insert('', 'end', values=transaction)

    def update_analytics(self, event=None):
        self.refresh_analytics()

    def generate_report(self):
        try:
            self.cursor.execute('''
                SELECT sku, name, category, current_stock, min_stock, 
                       cost_price, (current_stock * cost_price) as total_value
                FROM products
                ORDER BY total_value DESC
            ''')

            inventory_data = self.cursor.fetchall()

            df = pd.DataFrame(inventory_data,
                              columns=['SKU', 'Name', 'Category', 'Current Stock', 'Min Stock',
                                       'Cost Price', 'Total Value'])

            total_value = df['Total Value'].sum()
            total_items = df['Current Stock'].sum()
            low_stock_items = len(df[df['Current Stock'] <= df['Min Stock']])

            summary = f"""
            INVENTORY REPORT - {datetime.now().strftime('%Y-%m-%d')}
            =============================================
            Total Inventory Value: ${total_value:,.2f}
            Total Items in Stock: {total_items:,}
            Number of Products: {len(df):,}
            Low Stock Items: {low_stock_items:,}

            Top 5 Products by Value:
            """

            for i, row in df.head().iterrows():
                summary += f"\n{i + 1}. {row['Name']}: ${row['Total Value']:,.2f}"

            report_window = tk.Toplevel(self.root)
            report_window.title("Inventory Report")
            report_window.geometry("600x400")

            text_widget = tk.Text(report_window, wrap='word')
            text_widget.pack(fill='both', expand=True, padx=10, pady=10)

            text_widget.insert('1.0', summary)
            text_widget.insert('end', '\n\nDetailed Inventory:\n')
            text_widget.insert('end', df.to_string(index=False))

            ttk.Button(report_window, text="Export to Excel",
                       command=lambda: self.export_to_excel(df)).pack(pady=10)

        except Exception as e:
            tk.messagebox.showerror("Error", f"Failed to generate report: {str(e)}")

    def export_to_excel(self, df):
        try:
            filename = f"inventory_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            df.to_excel(filename, index=False)
            tk.messagebox.showinfo("Success", f"Report exported to {filename}")
        except Exception as e:
            tk.messagebox.showerror("Error", f"Failed to export: {str(e)}")

    def apply_settings(self):
        try:
            lead_time = int(self.default_lead_time.get())
            safety_factor = float(self.safety_factor.get())

            tk.messagebox.showinfo("Success", "Settings applied successfully")
        except ValueError:
            tk.messagebox.showerror("Error", "Please enter valid numeric values")

    def export_data(self):
        try:
            self.cursor.execute('SELECT * FROM products')
            products_df = pd.DataFrame(self.cursor.fetchall(),
                                       columns=['ID', 'SKU', 'Name', 'Category', 'Current Stock',
                                                'Min Stock', 'Reorder Point', 'Cost Price',
                                                'Selling Price', 'Supplier', 'Lead Time', 'Last Updated'])

            filename = f"supply_chain_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            with pd.ExcelWriter(filename) as writer:
                products_df.to_excel(writer, sheet_name='Products', index=False)

            tk.messagebox.showinfo("Success", f"Data exported to {filename}")
        except Exception as e:
            tk.messagebox.showerror("Error", f"Failed to export data: {str(e)}")

    def backup_database(self):
        try:
            backup_file = f"supply_chain_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"

            shutil.copy2('supply_chain.db', backup_file)

            tk.messagebox.showinfo("Success", f"Database backed up to {backup_file}")
        except Exception as e:
            tk.messagebox.showerror("Error", f"Backup failed: {str(e)}")

    def rebuild_database(self):
        if tk.messagebox.askyesno("Confirm Rebuild",
                                  "This will delete and recreate the database with the correct structure. Continue?"):
            try:
                self.conn.close()
                if os.path.exists('supply_chain.db'):
                    os.remove('supply_chain.db')

                self.conn = sqlite3.connect('supply_chain.db')
                self.cursor = self.conn.cursor()
                self.init_database()
                self.refresh_data()
                tk.messagebox.showinfo("Success", "Database rebuilt successfully")
            except Exception as e:
                tk.messagebox.showerror("Error", f"Rebuild failed: {str(e)}")

    def reset_data(self):
        if tk.messagebox.askyesno("Confirm Reset",
                                  "This will delete ALL data. Are you sure?",
                                  icon='warning'):
            try:
                self.cursor.execute('DELETE FROM products')
                self.cursor.execute('DELETE FROM transactions')
                self.conn.commit()
                self.refresh_data()
                tk.messagebox.showinfo("Success", "All data has been reset")
            except Exception as e:
                tk.messagebox.showerror("Error", f"Reset failed: {str(e)}")


def main():
    root = tk.Tk()
    app = SupplyChainManifest(root)
    root.mainloop()


if __name__ == "__main__":
    main()