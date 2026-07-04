"""
=====================================================================
   LIBRARY MANAGEMENT SYSTEM  -- TKINTER GUI VERSION
   Language   : Python 3
   GUI Toolkit: Tkinter (comes built into Python, no installation needed)
   Database   : SQLite3 (built-in, no installation needed)
   How to run : Open this file in IDLE and press F5 (Run Module)
=====================================================================

WHAT THIS PROGRAM DOES
-----------------------
This is the GUI (window-based) version of the Library Management
System. Instead of typing menu numbers in a console, you click
buttons, fill text boxes, and see data in neat tables (this is what
"Tkinter" gives us -- windows, buttons, tables, and pop-up forms).

The database logic (SQLite) is EXACTLY the same as the console
version -- only the way you interact with it has changed.

Screens included:
   1. Admin Login window
   2. Main window with tabs:
        - Books        (add / search / update / delete / view)
        - Students     (register / view)
        - Issue/Return (issue a book, return a book, fine shown)
        - Reports      (summary, overdue, most borrowed)
        - Recommend    (top rated books, by category)
=====================================================================
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import date, timedelta

# =====================================================================
# SECTION 1: SETTINGS  -->  EDIT ADMIN USERNAME / PASSWORD HERE
# =====================================================================
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

DB_NAME = "library.db"           # name of the database file
ISSUE_PERIOD_DAYS = 14            # a student gets 14 days to return a book
FINE_PER_DAY = 5                  # fine amount (in Rs) charged per day late


# =====================================================================
# SECTION 2: DATABASE HELPER FUNCTIONS
# (These are identical in purpose to the console version -- they just
#  RETURN data instead of printing it, so the GUI can display it.)
# =====================================================================
def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS books (
            book_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            title             TEXT NOT NULL,
            author            TEXT NOT NULL,
            category          TEXT NOT NULL,
            total_copies      INTEGER NOT NULL,
            available_copies  INTEGER NOT NULL,
            rating_total      INTEGER DEFAULT 0,
            rating_count      INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL,
            email        TEXT,
            phone        TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS issued_books (
            issue_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id      INTEGER NOT NULL,
            student_id   INTEGER NOT NULL,
            issue_date   TEXT NOT NULL,
            due_date     TEXT NOT NULL,
            return_date  TEXT,
            fine         INTEGER DEFAULT 0,
            status       TEXT DEFAULT 'Issued',
            FOREIGN KEY (book_id) REFERENCES books(book_id),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    conn.commit()
    conn.close()


def insert_sample_data():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM books")
    if cur.fetchone()[0] == 0:
        sample_books = [
            ("The Alchemist", "Paulo Coelho", "Fiction", 4, 4, 0, 0),
            ("Python Crash Course", "Eric Matthes", "Programming", 3, 3, 0, 0),
            ("A Brief History of Time", "Stephen Hawking", "Science", 2, 2, 0, 0),
            ("Introduction to Algorithms", "Thomas Cormen", "Programming", 2, 2, 0, 0),
            ("Wings of Fire", "A.P.J. Abdul Kalam", "Biography", 3, 3, 0, 0),
            ("Rich Dad Poor Dad", "Robert Kiyosaki", "Finance", 2, 2, 0, 0),
        ]
        cur.executemany("""
            INSERT INTO books (title, author, category, total_copies,
                                available_copies, rating_total, rating_count)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, sample_books)

    cur.execute("SELECT COUNT(*) FROM students")
    if cur.fetchone()[0] == 0:
        sample_students = [
            ("Vidhu", "vidhu@example.com", "9999900001"),
            ("Arjun", "arjun@example.com", "9999900002"),
            ("Meena", "meena@example.com", "9999900003"),
        ]
        cur.executemany("""
            INSERT INTO students (name, email, phone) VALUES (?, ?, ?)
        """, sample_students)

    conn.commit()
    conn.close()


def get_average_rating(rating_total, rating_count):
    if rating_count == 0:
        return "No ratings"
    return round(rating_total / rating_count, 1)


# ---- BOOK FUNCTIONS ----
def db_get_all_books():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM books ORDER BY book_id")
    rows = cur.fetchall()
    conn.close()
    return rows


def db_search_books(field, keyword):
    """field must be one of 'title', 'author', 'category'."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM books WHERE {field} LIKE ?", ('%' + keyword + '%',))
    rows = cur.fetchall()
    conn.close()
    return rows


def db_add_book(title, author, category, copies):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO books (title, author, category, total_copies,
                            available_copies, rating_total, rating_count)
        VALUES (?, ?, ?, ?, ?, 0, 0)
    """, (title, author, category, copies, copies))
    conn.commit()
    conn.close()


def db_update_book(book_id, title, author, category, new_total):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT total_copies, available_copies FROM books WHERE book_id = ?", (book_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return False, "Book ID not found."

    old_total, old_available = row
    difference = new_total - old_total
    available = old_available + difference
    if available < 0:
        available = 0

    cur.execute("""
        UPDATE books
        SET title = ?, author = ?, category = ?, total_copies = ?, available_copies = ?
        WHERE book_id = ?
    """, (title, author, category, new_total, available, book_id))
    conn.commit()
    conn.close()
    return True, "Book updated successfully."


def db_delete_book(book_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM issued_books WHERE book_id = ? AND status = 'Issued'
    """, (book_id,))
    if cur.fetchone()[0] > 0:
        conn.close()
        return False, "Cannot delete: a copy of this book is currently issued."

    cur.execute("DELETE FROM books WHERE book_id = ?", (book_id,))
    conn.commit()
    deleted = cur.rowcount
    conn.close()
    if deleted:
        return True, "Book deleted successfully."
    return False, "Book ID not found."


def db_check_availability(keyword):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT title, available_copies, total_copies FROM books WHERE title LIKE ?
    """, ('%' + keyword + '%',))
    rows = cur.fetchall()
    conn.close()
    return rows


# ---- STUDENT FUNCTIONS ----
def db_get_all_students():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students ORDER BY student_id")
    rows = cur.fetchall()
    conn.close()
    return rows


def db_register_student(name, email, phone):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO students (name, email, phone) VALUES (?, ?, ?)",
                (name, email, phone))
    conn.commit()
    student_id = cur.lastrowid
    conn.close()
    return student_id


# ---- ISSUE / RETURN FUNCTIONS ----
def db_issue_book(book_id, student_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT title, available_copies FROM books WHERE book_id = ?", (book_id,))
    book = cur.fetchone()
    cur.execute("SELECT name FROM students WHERE student_id = ?", (student_id,))
    student = cur.fetchone()

    if not book:
        conn.close()
        return False, "Book ID not found.", None, None
    if not student:
        conn.close()
        return False, "Student ID not found.", None, None
    if book[1] <= 0:
        conn.close()
        return False, f"'{book[0]}' has no available copies right now.", None, None

    issue_date = date.today()
    due_date = issue_date + timedelta(days=ISSUE_PERIOD_DAYS)

    cur.execute("""
        INSERT INTO issued_books (book_id, student_id, issue_date, due_date, status)
        VALUES (?, ?, ?, ?, 'Issued')
    """, (book_id, student_id, issue_date.isoformat(), due_date.isoformat()))

    cur.execute("UPDATE books SET available_copies = available_copies - 1 WHERE book_id = ?",
                (book_id,))

    conn.commit()
    conn.close()
    msg = f"'{book[0]}' issued to {student[0]}.\nDue date: {due_date.isoformat()}"
    return True, msg, issue_date.isoformat(), due_date.isoformat()


def db_get_issued_books():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT ib.issue_id, b.title, s.name, ib.due_date, ib.book_id
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.book_id
        JOIN students s ON ib.student_id = s.student_id
        WHERE ib.status = 'Issued'
        ORDER BY ib.issue_id
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def db_return_book(issue_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT book_id, due_date, status FROM issued_books WHERE issue_id = ?",
                (issue_id,))
    record = cur.fetchone()

    if not record:
        conn.close()
        return False, "Issue ID not found.", 0, None

    book_id, due_date_str, status = record
    if status == 'Returned':
        conn.close()
        return False, "This book has already been returned.", 0, None

    return_date = date.today()
    due_date = date.fromisoformat(due_date_str)
    days_late = (return_date - due_date).days
    fine = days_late * FINE_PER_DAY if days_late > 0 else 0

    cur.execute("""
        UPDATE issued_books SET return_date = ?, status = 'Returned', fine = ?
        WHERE issue_id = ?
    """, (return_date.isoformat(), fine, issue_id))

    cur.execute("UPDATE books SET available_copies = available_copies + 1 WHERE book_id = ?",
                (book_id,))

    conn.commit()
    conn.close()

    if fine > 0:
        msg = f"Returned {days_late} day(s) late.\nFINE TO BE PAID: Rs {fine}"
    else:
        msg = "Returned on time. No fine."
    return True, msg, fine, book_id


def db_add_rating(book_id, rating):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE books SET rating_total = rating_total + ?, rating_count = rating_count + 1
        WHERE book_id = ?
    """, (rating, book_id))
    conn.commit()
    conn.close()


# ---- REPORT FUNCTIONS ----
def db_report_summary():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*), SUM(total_copies), SUM(available_copies) FROM books")
    total_titles, total_copies, available_copies = cur.fetchone()

    cur.execute("SELECT COUNT(*) FROM issued_books WHERE status = 'Issued'")
    currently_issued = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM students")
    total_students = cur.fetchone()[0]

    conn.close()
    return {
        "total_titles": total_titles or 0,
        "total_copies": total_copies or 0,
        "available_copies": available_copies or 0,
        "currently_issued": currently_issued,
        "total_students": total_students,
    }


def db_report_overdue():
    conn = get_connection()
    cur = conn.cursor()
    today = date.today().isoformat()
    cur.execute("""
        SELECT b.title, s.name, ib.due_date
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.book_id
        JOIN students s ON ib.student_id = s.student_id
        WHERE ib.status = 'Issued' AND ib.due_date < ?
    """, (today,))
    rows = cur.fetchall()
    conn.close()

    result = []
    for title, name, due_date_str in rows:
        due_date = date.fromisoformat(due_date_str)
        days_late = (date.today() - due_date).days
        result.append((title, name, due_date_str, days_late))
    return result


def db_report_most_borrowed():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT b.title, COUNT(ib.issue_id) AS times_borrowed
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.book_id
        GROUP BY b.book_id
        ORDER BY times_borrowed DESC
        LIMIT 5
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def db_recommend(category):
    conn = get_connection()
    cur = conn.cursor()
    if category:
        cur.execute("""
            SELECT title, author, rating_total, rating_count FROM books
            WHERE category LIKE ? AND rating_count > 0
            ORDER BY (CAST(rating_total AS FLOAT) / rating_count) DESC
            LIMIT 5
        """, ('%' + category + '%',))
    else:
        cur.execute("""
            SELECT title, author, rating_total, rating_count FROM books
            WHERE rating_count > 0
            ORDER BY (CAST(rating_total AS FLOAT) / rating_count) DESC
            LIMIT 5
        """)
    rows = cur.fetchall()
    conn.close()
    return rows


# =====================================================================
# SECTION 3: SMALL REUSABLE GUI HELPER
# =====================================================================
def make_table(parent, columns, height=12):
    """Creates a Treeview (table) with a vertical scrollbar and returns it.
    'columns' is a list of (column_id, heading_text, width)."""
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True, padx=10, pady=10)

    col_ids = [c[0] for c in columns]
    tree = ttk.Treeview(frame, columns=col_ids, show="headings", height=height)
    for col_id, heading, width in columns:
        tree.heading(col_id, text=heading)
        tree.column(col_id, width=width, anchor="center")

    scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)

    tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    return tree


def fill_table(tree, rows):
    """Clears a Treeview and fills it with new rows."""
    for item in tree.get_children():
        tree.delete(item)
    for row in rows:
        tree.insert("", "end", values=row)


# =====================================================================
# SECTION 4: LOGIN WINDOW
# =====================================================================
class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Library Management System - Login")
        self.geometry("400x300")
        self.resizable(False, False)
        self.configure(bg="#1e3d59")

        tk.Label(self, text="LIBRARY MANAGEMENT SYSTEM", font=("Arial", 14, "bold"),
                 bg="#1e3d59", fg="white", wraplength=350, justify="center").pack(pady=(30, 5))
        tk.Label(self, text="Admin Login", font=("Arial", 11), bg="#1e3d59",
                 fg="#f5f0e1").pack(pady=(0, 20))

        form = tk.Frame(self, bg="#1e3d59")
        form.pack()

        tk.Label(form, text="Username:", bg="#1e3d59", fg="white").grid(
            row=0, column=0, sticky="e", padx=5, pady=8)
        self.username_entry = tk.Entry(form, width=22)
        self.username_entry.grid(row=0, column=1, padx=5, pady=8)

        tk.Label(form, text="Password:", bg="#1e3d59", fg="white").grid(
            row=1, column=0, sticky="e", padx=5, pady=8)
        self.password_entry = tk.Entry(form, width=22, show="*")
        self.password_entry.grid(row=1, column=1, padx=5, pady=8)

        tk.Button(self, text="Login", width=15, bg="#f5a623", font=("Arial", 10, "bold"),
                  command=self.check_login).pack(pady=15)

        self.username_entry.focus()
        self.bind("<Return>", lambda event: self.check_login())

    def check_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            self.destroy()
            app = MainApp()
            app.mainloop()
        else:
            messagebox.showerror("Login Failed", "Incorrect username or password.")
            self.password_entry.delete(0, "end")


# =====================================================================
# SECTION 5: MAIN APPLICATION WINDOW (with tabs)
# =====================================================================
class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Library Management System")
        self.geometry("950x620")

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        self.books_tab = BooksTab(notebook, self)
        self.students_tab = StudentsTab(notebook, self)
        self.issue_return_tab = IssueReturnTab(notebook, self)
        self.reports_tab = ReportsTab(notebook)
        self.recommend_tab = RecommendTab(notebook)

        notebook.add(self.books_tab, text="  Books  ")
        notebook.add(self.students_tab, text="  Students  ")
        notebook.add(self.issue_return_tab, text="  Issue / Return  ")
        notebook.add(self.reports_tab, text="  Reports  ")
        notebook.add(self.recommend_tab, text="  Recommendations  ")

    def refresh_everything(self):
        """Called after any change (issue/return/add/delete) so every
        tab shows the latest data."""
        self.books_tab.refresh()
        self.issue_return_tab.refresh()


# =====================================================================
# SECTION 6: BOOKS TAB
# =====================================================================
class BooksTab(ttk.Frame):
    def __init__(self, parent, main_app):
        super().__init__(parent)
        self.main_app = main_app

        # ---- Search bar ----
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=(10, 0))

        ttk.Label(top, text="Search by:").pack(side="left", padx=(0, 5))
        self.search_field = ttk.Combobox(top, values=["Title", "Author", "Category"],
                                          state="readonly", width=10)
        self.search_field.current(0)
        self.search_field.pack(side="left", padx=5)

        self.search_entry = ttk.Entry(top, width=25)
        self.search_entry.pack(side="left", padx=5)

        ttk.Button(top, text="Search", command=self.search).pack(side="left", padx=5)
        ttk.Button(top, text="Show All", command=self.refresh).pack(side="left", padx=5)

        # ---- Table ----
        columns = [
            ("id", "ID", 40),
            ("title", "Title", 220),
            ("author", "Author", 150),
            ("category", "Category", 110),
            ("total", "Total", 60),
            ("available", "Available", 70),
            ("rating", "Rating", 90),
        ]
        self.tree = make_table(self, columns, height=14)

        # ---- Action buttons ----
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Button(bottom, text="Add Book", command=self.open_add_form).pack(side="left", padx=5)
        ttk.Button(bottom, text="Update Selected", command=self.open_update_form).pack(side="left", padx=5)
        ttk.Button(bottom, text="Delete Selected", command=self.delete_selected).pack(side="left", padx=5)
        ttk.Button(bottom, text="Check Availability", command=self.check_availability).pack(side="left", padx=5)

        self.refresh()

    def get_display_rows(self, rows):
        display = []
        for (book_id, title, author, category, total, available,
             rating_total, rating_count) in rows:
            avg = get_average_rating(rating_total, rating_count)
            display.append((book_id, title, author, category, total, available, avg))
        return display

    def refresh(self):
        rows = db_get_all_books()
        fill_table(self.tree, self.get_display_rows(rows))

    def search(self):
        field_map = {"Title": "title", "Author": "author", "Category": "category"}
        field = field_map[self.search_field.get()]
        keyword = self.search_entry.get().strip()
        rows = db_search_books(field, keyword)
        if not rows:
            messagebox.showinfo("Search", "No matching books found.")
        fill_table(self.tree, self.get_display_rows(rows))

    def get_selected_book_id(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a book from the table first.")
            return None
        values = self.tree.item(selection[0], "values")
        return int(values[0])

    def open_add_form(self):
        form = tk.Toplevel(self)
        form.title("Add New Book")
        form.geometry("320x260")
        form.grab_set()  # makes this popup "modal"

        labels = ["Title", "Author", "Category", "Number of Copies"]
        entries = {}
        for i, label in enumerate(labels):
            ttk.Label(form, text=label + ":").pack(pady=(12 if i == 0 else 6, 0))
            entry = ttk.Entry(form, width=30)
            entry.pack()
            entries[label] = entry

        def save():
            title = entries["Title"].get().strip()
            author = entries["Author"].get().strip()
            category = entries["Category"].get().strip()
            copies_text = entries["Number of Copies"].get().strip()

            if not title or not author or not category or not copies_text:
                messagebox.showerror("Missing Info", "Please fill in every field.", parent=form)
                return
            try:
                copies = int(copies_text)
                if copies <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid Number", "Copies must be a positive number.", parent=form)
                return

            db_add_book(title, author, category, copies)
            messagebox.showinfo("Success", f"'{title}' added successfully!", parent=form)
            form.destroy()
            self.refresh()

        ttk.Button(form, text="Save Book", command=save).pack(pady=15)

    def open_update_form(self):
        book_id = self.get_selected_book_id()
        if book_id is None:
            return

        rows = [r for r in db_get_all_books() if r[0] == book_id]
        if not rows:
            messagebox.showerror("Error", "Book not found.")
            return
        book = rows[0]

        form = tk.Toplevel(self)
        form.title(f"Update Book (ID {book_id})")
        form.geometry("320x300")
        form.grab_set()

        fields = [("Title", book[1]), ("Author", book[2]),
                  ("Category", book[3]), ("Total Copies", book[4])]
        entries = {}
        for i, (label, value) in enumerate(fields):
            ttk.Label(form, text=label + ":").pack(pady=(12 if i == 0 else 6, 0))
            entry = ttk.Entry(form, width=30)
            entry.insert(0, str(value))
            entry.pack()
            entries[label] = entry

        def save():
            title = entries["Title"].get().strip()
            author = entries["Author"].get().strip()
            category = entries["Category"].get().strip()
            try:
                total = int(entries["Total Copies"].get().strip())
            except ValueError:
                messagebox.showerror("Invalid Number", "Total copies must be a number.", parent=form)
                return

            success, msg = db_update_book(book_id, title, author, category, total)
            if success:
                messagebox.showinfo("Success", msg, parent=form)
                form.destroy()
                self.refresh()
            else:
                messagebox.showerror("Error", msg, parent=form)

        ttk.Button(form, text="Save Changes", command=save).pack(pady=15)

    def delete_selected(self):
        book_id = self.get_selected_book_id()
        if book_id is None:
            return

        confirm = messagebox.askyesno("Confirm Delete",
                                       f"Are you sure you want to delete Book ID {book_id}?")
        if not confirm:
            return

        success, msg = db_delete_book(book_id)
        if success:
            messagebox.showinfo("Deleted", msg)
        else:
            messagebox.showerror("Cannot Delete", msg)
        self.refresh()

    def check_availability(self):
        keyword = simpledialog.askstring("Check Availability",
                                          "Enter book title (or part of it):", parent=self)
        if keyword is None:
            return
        rows = db_check_availability(keyword)
        if not rows:
            messagebox.showinfo("Availability", "No matching books found.")
            return

        lines = []
        for title, available, total in rows:
            status = "AVAILABLE" if available > 0 else "NOT AVAILABLE"
            lines.append(f"'{title}'  ->  {available}/{total} free  ->  {status}")
        messagebox.showinfo("Availability", "\n".join(lines))


# =====================================================================
# SECTION 7: STUDENTS TAB
# =====================================================================
class StudentsTab(ttk.Frame):
    def __init__(self, parent, main_app):
        super().__init__(parent)
        self.main_app = main_app

        columns = [
            ("id", "ID", 50),
            ("name", "Name", 200),
            ("email", "Email", 220),
            ("phone", "Phone", 140),
        ]
        self.tree = make_table(self, columns, height=16)

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", padx=10, pady=(0, 10))
        ttk.Button(bottom, text="Register New Student", command=self.open_add_form).pack(side="left", padx=5)
        ttk.Button(bottom, text="Refresh", command=self.refresh).pack(side="left", padx=5)

        self.refresh()

    def refresh(self):
        rows = db_get_all_students()
        fill_table(self.tree, rows)

    def open_add_form(self):
        form = tk.Toplevel(self)
        form.title("Register New Student")
        form.geometry("320x250")
        form.grab_set()

        labels = ["Name", "Email", "Phone"]
        entries = {}
        for i, label in enumerate(labels):
            ttk.Label(form, text=label + ":").pack(pady=(12 if i == 0 else 6, 0))
            entry = ttk.Entry(form, width=30)
            entry.pack()
            entries[label] = entry

        def save():
            name = entries["Name"].get().strip()
            email = entries["Email"].get().strip()
            phone = entries["Phone"].get().strip()

            if not name:
                messagebox.showerror("Missing Info", "Student name is required.", parent=form)
                return

            student_id = db_register_student(name, email, phone)
            messagebox.showinfo("Success",
                                 f"Student registered! Student ID = {student_id}", parent=form)
            form.destroy()
            self.refresh()

        ttk.Button(form, text="Register", command=save).pack(pady=15)


# =====================================================================
# SECTION 8: ISSUE / RETURN TAB
# =====================================================================
class IssueReturnTab(ttk.Frame):
    def __init__(self, parent, main_app):
        super().__init__(parent)
        self.main_app = main_app

        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)

        left = ttk.LabelFrame(container, text="Issue a Book")
        left.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        right = ttk.LabelFrame(container, text="Return a Book")
        right.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        # ---- LEFT: Issue section ----
        ttk.Label(left, text="Available Books:").pack(anchor="w", padx=8, pady=(8, 0))
        self.books_tree = make_table(
            left, [("id", "ID", 40), ("title", "Title", 180), ("available", "Available", 70)],
            height=8)

        ttk.Label(left, text="Students:").pack(anchor="w", padx=8, pady=(8, 0))
        self.students_tree = make_table(
            left, [("id", "ID", 40), ("name", "Name", 180)], height=6)

        ttk.Button(left, text="Issue Selected Book to Selected Student",
                   command=self.issue_selected).pack(pady=10)

        # ---- RIGHT: Return section ----
        ttk.Label(right, text="Currently Issued Books:").pack(anchor="w", padx=8, pady=(8, 0))
        self.issued_tree = make_table(
            right, [("issue_id", "Issue ID", 60), ("title", "Title", 160),
                    ("student", "Student", 110), ("due", "Due Date", 90)],
            height=12)

        ttk.Button(right, text="Return Selected Book",
                   command=self.return_selected).pack(pady=10)

        self.refresh()

    def refresh(self):
        books = db_get_all_books()
        book_rows = [(b[0], b[1], b[5]) for b in books]  # id, title, available
        fill_table(self.books_tree, book_rows)

        students = db_get_all_students()
        student_rows = [(s[0], s[1]) for s in students]  # id, name
        fill_table(self.students_tree, student_rows)

        issued = db_get_issued_books()
        issued_rows = [(row[0], row[1], row[2], row[3]) for row in issued]
        fill_table(self.issued_tree, issued_rows)

    def issue_selected(self):
        book_selection = self.books_tree.selection()
        student_selection = self.students_tree.selection()

        if not book_selection or not student_selection:
            messagebox.showwarning("Selection Needed",
                                    "Please select one book AND one student.")
            return

        book_id = int(self.books_tree.item(book_selection[0], "values")[0])
        student_id = int(self.students_tree.item(student_selection[0], "values")[0])

        success, msg, issue_date, due_date = db_issue_book(book_id, student_id)
        if success:
            messagebox.showinfo("Book Issued", msg)
        else:
            messagebox.showerror("Cannot Issue", msg)

        self.refresh()
        self.main_app.books_tab.refresh()

    def return_selected(self):
        selection = self.issued_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select an issued book to return.")
            return

        values = self.issued_tree.item(selection[0], "values")
        issue_id = int(values[0])
        book_title = values[1]

        success, msg, fine, book_id = db_return_book(issue_id)
        if success:
            messagebox.showinfo("Book Returned", msg)
            self.ask_for_rating(book_id, book_title)
        else:
            messagebox.showerror("Cannot Return", msg)

        self.refresh()
        self.main_app.books_tab.refresh()

    def ask_for_rating(self, book_id, book_title):
        answer = messagebox.askyesno("Rate this Book",
                                      f"Would you like to rate '{book_title}' (1-5)?")
        if not answer:
            return

        rating = simpledialog.askinteger(
            "Rate this Book", "Enter a rating from 1 (poor) to 5 (excellent):",
            minvalue=1, maxvalue=5, parent=self)

        if rating is not None:
            db_add_rating(book_id, rating)
            messagebox.showinfo("Thank You", "Thanks for your feedback!")


# =====================================================================
# SECTION 9: REPORTS TAB
# =====================================================================
class ReportsTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)

        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=10)

        ttk.Button(top, text="Library Summary", command=self.show_summary).pack(side="left", padx=5)
        ttk.Button(top, text="Overdue Books", command=self.show_overdue).pack(side="left", padx=5)
        ttk.Button(top, text="Most Borrowed Books", command=self.show_most_borrowed).pack(side="left", padx=5)

        self.info_label = ttk.Label(self, text="", font=("Arial", 10), justify="left")
        self.info_label.pack(anchor="w", padx=15, pady=(0, 5))

        self.columns_overdue = [
            ("title", "Book Title", 220), ("student", "Student", 150),
            ("due", "Due Date", 100), ("days_late", "Days Late", 90),
        ]
        self.columns_borrowed = [
            ("title", "Book Title", 300), ("times", "Times Borrowed", 130),
        ]

        self.tree = make_table(self, self.columns_overdue, height=14)
        self.table_frame = self.tree.master  # remember the table's own frame

    def rebuild_table(self, columns):
        # remove ONLY the old table frame (not the button bar above it)
        # and build a new one with different columns
        self.table_frame.destroy()
        self.tree = make_table(self, columns, height=14)
        self.table_frame = self.tree.master

    def show_summary(self):
        data = db_report_summary()
        text = (f"Total book titles         : {data['total_titles']}\n"
                f"Total book copies         : {data['total_copies']}\n"
                f"Copies currently available: {data['available_copies']}\n"
                f"Copies currently issued   : {data['currently_issued']}\n"
                f"Total registered students : {data['total_students']}")
        self.info_label.config(text=text)
        self.rebuild_table(self.columns_overdue)  # clears the table area

    def show_overdue(self):
        self.info_label.config(text="")
        self.rebuild_table(self.columns_overdue)
        rows = db_report_overdue()
        if not rows:
            messagebox.showinfo("Overdue Books", "No overdue books. Everything is on time!")
            return
        fill_table(self.tree, rows)

    def show_most_borrowed(self):
        self.info_label.config(text="")
        self.rebuild_table(self.columns_borrowed)
        rows = db_report_most_borrowed()
        if not rows:
            messagebox.showinfo("Most Borrowed", "No books have been issued yet.")
            return
        fill_table(self.tree, rows)


# =====================================================================
# SECTION 10: RECOMMENDATIONS TAB
# =====================================================================
class RecommendTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)

        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=10)

        ttk.Label(top, text="Category (leave blank for top rated overall):").pack(side="left")
        self.category_entry = ttk.Entry(top, width=25)
        self.category_entry.pack(side="left", padx=8)
        ttk.Button(top, text="Get Recommendations", command=self.recommend).pack(side="left")

        columns = [
            ("title", "Book Title", 260), ("author", "Author", 200), ("rating", "Rating", 100),
        ]
        self.tree = make_table(self, columns, height=14)

    def recommend(self):
        category = self.category_entry.get().strip()
        rows = db_recommend(category)

        if not rows:
            fill_table(self.tree, [])
            messagebox.showinfo(
                "Recommendations",
                "Not enough ratings yet. Issue, return, and rate a few books first!")
            return

        display = []
        for title, author, rating_total, rating_count in rows:
            avg = get_average_rating(rating_total, rating_count)
            display.append((title, author, f"{avg}/5"))
        fill_table(self.tree, display)


# =====================================================================
# SECTION 11: PROGRAM STARTS HERE
# =====================================================================
if __name__ == "__main__":
    create_tables()          # make sure the database and tables exist
    insert_sample_data()     # add sample books/students (only once)

    login = LoginWindow()
    login.mainloop()
