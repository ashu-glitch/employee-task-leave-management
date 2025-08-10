
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
DB_PATH = "database.db"

class ETLMSApp:
    def __init__(self, root):
        self.root = root
        root.title("Employee Task & Leave Management System")
        root.geometry("900x600")
        self.conn = sqlite3.connect(DB_PATH)
        self.create_widgets()
        self.show_login()

    def create_widgets(self):
        self.main_frame = ttk.Frame(self.root, padding=10)
        self.main_frame.pack(fill="both", expand=True)
        self.header = ttk.Label(self.main_frame, text="Employee Task & Leave Management System", font=("Helvetica", 16, "bold"))
        self.header.pack(pady=6)
        self.content = ttk.Frame(self.main_frame)
        self.content.pack(fill="both", expand=True)

    def clear_content(self):
        for child in self.content.winfo_children():
            child.destroy()

    def show_login(self):
        self.clear_content()
        frame = ttk.Frame(self.content, padding=10)
        frame.pack(pady=20)
        ttk.Label(frame, text="Login as Admin", font=("Helvetica", 14)).grid(row=0, columnspan=2, pady=8)
        ttk.Label(frame, text="Username:").grid(row=1, column=0, sticky="e")
        self.username_entry = ttk.Entry(frame); self.username_entry.grid(row=1, column=1)
        ttk.Label(frame, text="Password:").grid(row=2, column=0, sticky="e")
        self.password_entry = ttk.Entry(frame, show="*"); self.password_entry.grid(row=2, column=1)
        ttk.Button(frame, text="Login", command=self.handle_login).grid(row=3, columnspan=2, pady=10)
        ttk.Button(frame, text="Continue as Employee (no login)", command=self.show_employee_view).grid(row=4, columnspan=2, pady=6)

    def handle_login(self):
        user = self.username_entry.get().strip(); pwd = self.password_entry.get().strip()
        cur = self.conn.cursor()
        cur.execute("SELECT id FROM admins WHERE username=? AND password=?", (user, pwd))
        if cur.fetchone():
            self.show_admin_dashboard()
        else:
            messagebox.showerror("Login failed", "Incorrect admin credentials")

    def show_admin_dashboard(self):
        self.clear_content()
        frame = ttk.Frame(self.content); frame.pack(fill="both", expand=True)
        left = ttk.Frame(frame, padding=8); left.pack(side="left", fill="y")
        ttk.Label(left, text="Employees", font=("Helvetica", 12, "bold")).pack()
        self.emp_list = tk.Listbox(left, width=30, height=20); self.emp_list.pack(pady=6)
        ttk.Button(left, text="Refresh Employees", command=self.load_employees).pack(pady=4)
        ttk.Button(left, text="Add Employee", command=self.add_employee).pack(pady=4)
        ttk.Button(left, text="Assign Task to Selected", command=self.assign_task_to_selected).pack(pady=4)
        right = ttk.Frame(frame, padding=8); right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, text="Tasks", font=("Helvetica", 12, "bold")).pack(anchor="w")
        self.tasks_tree = ttk.Treeview(right, columns=("emp","title","status"), show="headings")
        self.tasks_tree.heading("emp", text="Employee"); self.tasks_tree.heading("title", text="Title"); self.tasks_tree.heading("status", text="Status")
        self.tasks_tree.pack(fill="both", expand=True, pady=6)
        ttk.Button(right, text="Refresh Tasks", command=self.load_tasks).pack(pady=4)
        ttk.Label(right, text="Leave Requests", font=("Helvetica", 12, "bold")).pack(anchor="w", pady=(12,0))
        self.leaves_tree = ttk.Treeview(right, columns=("emp","period","reason","status","id"), show="headings")
        for col in ("emp","period","reason","status"): self.leaves_tree.heading(col, text=col.capitalize())
        self.leaves_tree.pack(fill="both", expand=True, pady=6)
        ttk.Button(right, text="Refresh Leaves", command=self.load_leaves).pack(pady=4)
        ttk.Button(right, text="Approve Selected Leave", command=lambda: self.update_leave_status("Approved")).pack(side="left", padx=6)
        ttk.Button(right, text="Reject Selected Leave", command=lambda: self.update_leave_status("Rejected")).pack(side="left", padx=6)
        self.load_employees(); self.load_tasks(); self.load_leaves()

    def load_employees(self):
        self.emp_list.delete(0, "end")
        cur = self.conn.cursor(); cur.execute("SELECT id, name, position FROM employees ORDER BY id")
        for r in cur.fetchall(): self.emp_list.insert("end", f"{r[0]} - {r[1]} ({r[2]})")

    def add_employee(self):
        name = simpledialog.askstring("Add Employee", "Employee name:"); 
        if not name: return
        email = simpledialog.askstring("Add Employee", "Employee email:")
        position = simpledialog.askstring("Add Employee", "Position:")
        cur = self.conn.cursor(); cur.execute("INSERT INTO employees (name,email,position) VALUES (?,?,?)", (name,email or "", position or "")); self.conn.commit(); self.load_employees()

    def assign_task_to_selected(self):
        sel = self.emp_list.curselection()
        if not sel: messagebox.showwarning("Select employee", "Please select an employee first"); return
        text = self.emp_list.get(sel[0]); emp_id = int(text.split(" - ")[0])
        title = simpledialog.askstring("Assign Task", "Task title:"); 
        if not title: return
        desc = simpledialog.askstring("Assign Task", "Task description:")
        cur = self.conn.cursor(); cur.execute("INSERT INTO tasks (employee_id, title, description) VALUES (?,?,?)", (emp_id, title, desc or ""))
        self.conn.commit(); messagebox.showinfo("Assigned", "Task assigned successfully"); self.load_tasks()

    def load_tasks(self):
        for i in self.tasks_tree.get_children(): self.tasks_tree.delete(i)
        cur = self.conn.cursor(); cur.execute("SELECT t.id, e.name, t.title, t.status FROM tasks t LEFT JOIN employees e ON t.employee_id=e.id ORDER BY t.id DESC")
        for r in cur.fetchall(): self.tasks_tree.insert("", "end", values=(r[1] or "N/A", r[2], r[3]))

    def load_leaves(self):
        for i in self.leaves_tree.get_children(): self.leaves_tree.delete(i)
        cur = self.conn.cursor(); cur.execute("SELECT l.id, e.name, l.start_date, l.end_date, l.reason, l.status FROM leaves l LEFT JOIN employees e ON l.employee_id=e.id ORDER BY l.requested_at DESC")
        for r in cur.fetchall():
            period = f"{r[2]} to {r[3]}"
            self.leaves_tree.insert("", "end", values=(r[1] or "N/A", period, r[4], r[5], r[0]))

    def update_leave_status(self, new_status):
        sel = self.leaves_tree.selection()
        if not sel: messagebox.showwarning("Select leave", "Please select a leave request"); return
        item = self.leaves_tree.item(sel[0]); leave_id = item['values'][4]
        cur = self.conn.cursor(); cur.execute("UPDATE leaves SET status=? WHERE id=?", (new_status, leave_id)); self.conn.commit(); messagebox.showinfo("Updated", f"Leave {new_status}"); self.load_leaves()

    def show_employee_view(self):
        self.clear_content()
        frame = ttk.Frame(self.content, padding=10); frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Employee View (No login)", font=("Helvetica", 14)).pack(pady=6)
        self.emp_tree = ttk.Treeview(frame, columns=("id","name","pos"), show="headings")
        for col,head in (("id","ID"),("name","Name"),("pos","Position")): self.emp_tree.heading(col, text=head)
        self.emp_tree.pack(fill="x", pady=6)
        ttk.Button(frame, text="Refresh Employees", command=self.load_emp_table).pack(pady=4)
        ttk.Button(frame, text="Submit Leave Request", command=self.submit_leave_dialog).pack(pady=4)
        ttk.Button(frame, text="Back to Login", command=self.show_login).pack(pady=4)
        self.load_emp_table()

    def load_emp_table(self):
        for i in self.emp_tree.get_children(): self.emp_tree.delete(i)
        cur = self.conn.cursor(); cur.execute("SELECT id, name, position FROM employees ORDER BY id")
        for r in cur.fetchall(): self.emp_tree.insert("", "end", values=(r[0], r[1], r[2]))

    def submit_leave_dialog(self):
        emp_id = simpledialog.askinteger("Leave", "Enter your Employee ID (see list):")
        if not emp_id: return
        start = simpledialog.askstring("Leave", "Start date (YYYY-MM-DD):")
        end = simpledialog.askstring("Leave", "End date (YYYY-MM-DD):")
        reason = simpledialog.askstring("Leave", "Reason for leave:")
        cur = self.conn.cursor(); cur.execute("INSERT INTO leaves (employee_id, start_date, end_date, reason) VALUES (?,?,?,?)", (emp_id, start, end, reason or "")); self.conn.commit(); messagebox.showinfo("Requested", "Leave request submitted")

    def on_close(self):
        self.conn.close(); self.root.destroy()

if __name__ == "__main__":
    import tkinter as tk
    root = tk.Tk()
    app = ETLMSApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
