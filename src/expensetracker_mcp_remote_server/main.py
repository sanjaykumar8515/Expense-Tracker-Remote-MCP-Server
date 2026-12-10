from fastmcp import FastMCP
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

mcp = FastMCP(name="Remote-ExpenseTracker")

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        ''')
        conn.commit()

init_db()

@mcp.tool
def add_expense(date: str, amount: float, category: str, subcategory: str = '', note: str = '') -> dict:
    """Add a new expense to the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO expenses (date, amount, category, subcategory, note)
            VALUES (?, ?, ?, ?, ?)
        ''', (date, amount, category, subcategory, note))
        conn.commit()
        return {"status": "expense added successfully", "id": cursor.lastrowid}


@mcp.tool
def list_expenses(start_date:str=None, end_date:str=None):
    """List expenses within an inclusive date range."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, date, amount,category,subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY id ASC
             """,
             (start_date, end_date)
       )
        cols = [column[0] for column in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@mcp.tool
def summarize(start_date:str=None, end_date:str=None, category:str=None):
    """Summarize expenses by category within an inclusive date range."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        query = (
            """
            SELECT category, SUM(amount) as total
            FROM expenses
            WHERE date BETWEEN ? AND ?
            """
        )
        params = [start_date, end_date]

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " GROUP BY category ORDER BY category ASC"

        cursor.execute(query, params)
        cols = [column[0] for column in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]

@mcp.tool
def update_expense(expense_id:int, date:str=None, amount:float=None, category:str=None, subcategory:str=None, note:str=None) -> dict:
    """Update an existing expense in the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        fields = []
        params = []

        if date is not None:
            fields.append("date = ?")
            params.append(date)
        if amount is not None:
            fields.append("amount = ?")
            params.append(amount)
        if category is not None:
            fields.append("category = ?")
            params.append(category)
        if subcategory is not None:
            fields.append("subcategory = ?")
            params.append(subcategory)
        if note is not None:
            fields.append("note = ?")
            params.append(note)

        if not fields:
            return {"status": "no fields to update"}

        params.append(expense_id)
        query = f"UPDATE expenses SET {', '.join(fields)} WHERE id = ?"
        cursor.execute(query, params)
        conn.commit()
        return {"status": "expense updated successfully", "updated_count": cursor.rowcount}

@mcp.tool
def delete_expense(amount:float, category:str) -> dict:
    """Delete an expense from the database based on amount and category."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            DELETE FROM expenses
            WHERE amount = ? AND category = ?
        ''', (amount, category))
        conn.commit()
        return {"status": "expense deleted successfully", "deleted_count": cursor.rowcount}
    

@mcp.resource("expense://categories", mime_type="application/json")
def categories():
    """Return the list of categories from the categories.json file."""
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()
    
if __name__ == "__main__":
    # Start the FastMCP server
    mcp.start(host="0.0.0.0", port=8000, transport="http") 