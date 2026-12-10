from fastmcp import FastMCP
import os
import asyncio
import json
import aiosqlite

import shutil
import sqlite3
import tempfile

# The package folder is read-only on hosted deployments, so keep the database
# in a writable location. Override with EXPENSE_DB_PATH (e.g. a persistent volume).
BUNDLED_DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
DB_PATH = os.environ.get(
    "EXPENSE_DB_PATH",
    os.path.join(tempfile.gettempdir(), "expensetracker", "expenses.db"),
)


def _prepare_db():
    """Create the writable DB (seeded from the bundled copy) and its table."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if not os.path.exists(DB_PATH) and os.path.exists(BUNDLED_DB_PATH):
        shutil.copyfile(BUNDLED_DB_PATH, DB_PATH)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        ''')


# Runs on import, so hosts that load `mcp` without __main__ still get a ready DB.
_prepare_db()
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

mcp = FastMCP(name="Remote-ExpenseTracker")

async def init_db():
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        ''')
        await conn.commit()

@mcp.tool
async def add_expense(date: str, amount: float, category: str, subcategory: str = '', note: str = '') -> dict:
    """Add a new expense to the database."""
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.execute('''
            INSERT INTO expenses (date, amount, category, subcategory, note)
            VALUES (?, ?, ?, ?, ?)
        ''', (date, amount, category, subcategory, note))
        await conn.commit()
        return {"status": "expense added successfully", "id": cursor.lastrowid}


@mcp.tool
async def list_expenses(start_date:str=None, end_date:str=None):
    """List expenses within an inclusive date range."""
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.execute(
            """
            SELECT id, date, amount,category,subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY id ASC
             """,
             (start_date, end_date)
       )
        cols = [column[0] for column in cursor.description]
        return [dict(zip(cols, row)) for row in await cursor.fetchall()]


@mcp.tool
async def summarize(start_date:str=None, end_date:str=None, category:str=None):
    """Summarize expenses by category within an inclusive date range."""
    async with aiosqlite.connect(DB_PATH) as conn:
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

        cursor = await conn.execute(query, params)
        cols = [column[0] for column in cursor.description]
        return [dict(zip(cols, row)) for row in await cursor.fetchall()]

@mcp.tool
async def update_expense(expense_id:int, date:str=None, amount:float=None, category:str=None, subcategory:str=None, note:str=None) -> dict:
    """Update an existing expense in the database."""
    async with aiosqlite.connect(DB_PATH) as conn:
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
        cursor = await conn.execute(query, params)
        await conn.commit()
        return {"status": "expense updated successfully", "updated_count": cursor.rowcount}

@mcp.tool
async def delete_expense(amount:float, category:str) -> dict:
    """Delete an expense from the database based on amount and category."""
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.execute('''
            DELETE FROM expenses
            WHERE amount = ? AND category = ?
        ''', (amount, category))
        await conn.commit()
        return {"status": "expense deleted successfully", "deleted_count": cursor.rowcount}
    

@mcp.resource("expense://categories", mime_type="application/json")
def categories():
    """Return the list of categories from the categories.json file."""
    with open(CATEGORIES_PATH, encoding="utf-8") as f:
        return json.load(f)

if __name__ == "__main__":
    asyncio.run(init_db())
    mcp.run(transport="http", host="127.0.0.1", port=8000)
