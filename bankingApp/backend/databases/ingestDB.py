import os
import sqlite3
from datetime import timedelta
from pathlib import Path

###Database sits next to this file. Set INGEST_DB_PATH to use a different one (demo data, tests)
DB_PATH = os.environ.get("INGEST_DB_PATH", str(Path(__file__).resolve().parent / "ingestDB.db"))
 
def createTable():
    conn = sqlite3.connect(DB_PATH)
    
    try:
        with conn:
            conn.execute("""
                        CREATE TABLE IF NOT EXISTS ingest(
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT,
                        CCard TEXT,
                        amount REAL DEFAULT 0,
                        total REAL DEFAULT 0,
                        CLimit REAL DEFAULT 0,
                        utilization REAL DEFAULT 0,
                        desc TEXT DEFAULT NULL,
                        payment REAL DEFAULT 0
                        )
                        """)
    finally:
        conn.close()


###ADDS PAYMENT COLUMN TO OLDER DATABASES (payments used to only be stored inside total)
def addPaymentColumn():
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            columns = [row[1] for row in conn.execute("PRAGMA table_info(ingest)").fetchall()]

            if "payment" not in columns:
                conn.execute("ALTER TABLE ingest ADD COLUMN payment REAL DEFAULT 0")

                ###Payment rows have no amount, so payment = drop in total from that card's previous row
                all_rows = conn.execute("SELECT id, CCard, amount, total FROM ingest ORDER BY id").fetchall()
                prev_totals = {}

                for id, CCard, amount, total in all_rows:
                    prev_total = prev_totals.get(CCard, 0)

                    if not amount and total is not None:
                        payment = round(prev_total - total, 2)
                        conn.execute("UPDATE ingest SET payment = ? WHERE id = ?", (payment, id))

                    prev_totals[CCard] = total
    finally:
        conn.close()


#######RECALCULATES TOTAL/UTILIZATION FOR EVERY ROW OF A CARD (keeps later rows correct after edits)
def recalculateCard(card_name):
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            all_rows = conn.execute("SELECT id, amount, payment, CLimit FROM ingest WHERE CCard = ? ORDER BY id", (card_name,)).fetchall()

            total = 0
            for id, amount, payment, CLimit in all_rows:
                total = round(total + (amount or 0) - (payment or 0), 2)
                utilization = round(total * 100 / CLimit, 2) if CLimit else 0

                conn.execute("UPDATE ingest SET total = ?, utilization = ? WHERE id = ?", (total, utilization, id))
    finally:
        conn.close()

###TABLE FOR CREDIT CARD
def createCardsTable():
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            conn.execute("""
                        CREATE TABLE IF NOT EXISTS cards 
                        (card_name TEXT PRIMARY KEY, 
                        credit_limit REAL NOT NULL)""")
    finally:
        conn.close()



def intake(card_name, credit_limit):
    conn = sqlite3.connect(DB_PATH)
    user_data = (card_name, credit_limit)
    try:
        with conn:
            conn.execute("""
            INSERT INTO cards (card_name, credit_limit)
            VALUES (?, ?)
            ON CONFLICT (card_name) 
            DO UPDATE SET credit_limit = excluded.credit_limit
""", user_data)
    finally:
        conn.close()



def printTable():
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            ingest = conn.execute("SELECT id, date, CCard, amount, payment, total, CLimit, utilization, desc FROM ingest ORDER BY id DESC")
            all_rows = ingest.fetchall()

            for id, date, CCard, amount, payment, total, CLimit, utilization, desc in all_rows:
                print(f"""ID: {id} | Date: {date} | Credit Card: {CCard} | Description: {desc}
Money Spent: {amount} | Payment: {payment} | Total Debt: {total} | Credit Limit: {CLimit} | Utilization: {utilization}%
""")
                
    finally:
        conn.close()


#########NEW ROW FOR NEW CREDIT CARD 
def initTable(date, amount, CCard, util, desc, total, CLimit):
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            user_data = (str(date), amount, CCard, util, desc, total, CLimit)
            conn.execute("INSERT INTO ingest (date, amount, CCard, utilization, desc, total, CLimit) VALUES (?, ?, ?, ?, ?, ?, ?)", user_data)
    finally:
        conn.close()


########REMOVE ROWS
def removeTable(row_id):
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            card = conn.execute("SELECT CCard FROM ingest WHERE id = ?", (row_id,)).fetchone()

            if card is None:
                raise ValueError(f"No row found with id {row_id}")

            conn.execute("DELETE FROM ingest WHERE id = ?", (row_id,))
    finally:
        conn.close()

    recalculateCard(card[0])


########REMOVE ALL ROWS
def removeAllRows():
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            cur = conn.execute("DELETE FROM ingest")
            return cur.rowcount
    finally:
        conn.close()


#######UPDATE DATE
def modifyDateTable(date, row_id):
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            user_data = (str(date), row_id)

            conn.execute("UPDATE ingest SET date = ? WHERE id = ?", user_data)
    finally:
        conn.close()



#######TO MODIFY EXPENSES
def modifyExpensesFunc(row_id, expense_update):
    conn = sqlite3.connect(DB_PATH)
    try:
        with conn:
            card = conn.execute("SELECT CCard FROM ingest WHERE id = ?", (row_id,)).fetchone()

            if card is None:
                raise ValueError(f"No expense found with id {row_id}")

            conn.execute("UPDATE ingest SET amount = ? WHERE id = ?", (expense_update, row_id))
    finally:
        conn.close()

    ###Rebuild totals so every row after this one carries the change forward
    recalculateCard(card[0])


def printCardNames():
    conn = sqlite3.connect(DB_PATH)
    try: 
        with conn:
            ingest = conn.execute("SELECT CCard, CLimit, total FROM ingest WHERE id IN (SELECT MAX(id) FROM ingest GROUP BY CCard) ORDER BY id DESC LIMIT 5")
            all_rows = ingest.fetchall()
            
            for CCard, CLimit, total in all_rows:
                print(f"Credit Card: {CCard} | Total Debt: ${total} | Credit Limit: ${CLimit}")
    finally:
        conn.close()


#######PURCHASES MADE TODAY
def todaySpending(day, amount, card_name, desc):
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            card = conn.execute("SELECT credit_limit FROM cards WHERE card_name = ?", (card_name,)
                                ).fetchone()

            if card is None:
                raise ValueError(f"No credit limit found for {card_name}")

            credit_limit = float(card[0])

            prev_row = conn.execute("SELECT COALESCE(total, 0) FROM ingest WHERE CCard = ? ORDER BY id DESC LIMIT 1", (card_name,)
                                      ).fetchone()

            prev_total = prev_row[0] if prev_row else 0

            total = round(float(prev_total) + float(amount), 2)

            utilization = (round(total * 100 / credit_limit, 2) if credit_limit > 0 else 0)

            conn.execute("INSERT INTO ingest (date, amount, CCard, desc, total, CLimit, utilization) VALUES (?, ?, ?, ?, ?, ?, ?)", (str(day), amount, card_name, desc, total, credit_limit, utilization))
                        

    finally:
        conn.close()





#####FUNCTION FOR CREDIT CARD PAYMENTS
def cardPaymentsUpdate(day, payment, card_name):
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            
            prev_row = conn.execute("SELECT total, CLimit FROM ingest WHERE CCard = ? ORDER BY id DESC LIMIT 1", (card_name,)).fetchone()

            if prev_row is None:
                raise ValueError(f"No card found with name {card_name}")

            curr_total, prev_limit = prev_row

            new_total = round(float(curr_total) - payment, 2)

            utilization = round((new_total / float(prev_limit))* 100, 2) if prev_limit else 0
            conn.execute("INSERT INTO ingest (date, amount, payment, total, CCard, utilization, CLimit) VALUES(?, ?, ?, ?, ?, ?, ?)", (str(day), 0, payment, new_total, card_name, utilization, prev_limit))

    finally:
        conn.close()


###Function to chart dates for visualization (every day from date1 to date2, days with no spending are 0)
def chartData(date1, date2):
    conn = sqlite3.connect(DB_PATH)

    try:
        ingest = conn.execute("SELECT date, SUM(amount) FROM ingest WHERE date BETWEEN ? and ? GROUP BY date ORDER BY date", (str(date1), str(date2)))
        spent = dict(ingest.fetchall())
    finally:
        conn.close()

    all_rows = []
    curr_date = date1

    while curr_date <= date2:
        all_rows.append((str(curr_date), spent.get(str(curr_date), 0)))
        curr_date += timedelta(days=1)

    return all_rows


#######UPDATE DESCRIPTION
def modifyDescTable(row_id, desc):
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            user_data = (desc, row_id)

            cur = conn.execute("UPDATE ingest SET desc = ? WHERE id = ?", user_data)

            if cur.rowcount == 0:
                raise ValueError(f"No row found with id {row_id}")
    finally:
        conn.close()


#######UPDATE CREDIT LIMIT
def modifyLimitTable(card_name, new_limit):
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            cur = conn.execute("UPDATE cards SET credit_limit = ? WHERE card_name = ?", (new_limit, card_name))

            if cur.rowcount == 0:
                raise ValueError(f"No card found with name {card_name}")

            ###Latest row holds the current debt, so update its limit and utilization
            conn.execute("""
UPDATE ingest
SET CLimit = :new_limit,
utilization = ROUND(total * 100.0 / NULLIF(:new_limit, 0), 2)
WHERE id = (SELECT MAX(id) FROM ingest WHERE CCard = :card_name)
""", {"new_limit": new_limit, "card_name": card_name})
    finally:
        conn.close()


#######LATEST ROW FOR EACH CARD (CURRENT DEBT/LIMIT/UTILIZATION)
def latestCardData():
    conn = sqlite3.connect(DB_PATH)

    try:
        ingest = conn.execute("""
SELECT CCard, total, CLimit, utilization FROM ingest
WHERE id IN (SELECT MAX(id) FROM ingest GROUP BY CCard)
ORDER BY CCard
""")
        return ingest.fetchall()
    finally:
        conn.close()


#######ALL ROWS (SAME AS printTable BUT RETURNS THEM FOR THE FRONTEND)
def allRows():
    conn = sqlite3.connect(DB_PATH)

    try:
        ingest = conn.execute("SELECT id, date, CCard, amount, payment, total, CLimit, utilization, desc FROM ingest ORDER BY id DESC")
        return ingest.fetchall()
    finally:
        conn.close()


#######TOTAL SPENDING FOR EACH CARD
def spendingPerCard():
    conn = sqlite3.connect(DB_PATH)

    try:
        ingest = conn.execute("SELECT CCard, COALESCE(SUM(amount), 0) FROM ingest GROUP BY CCard ORDER BY CCard")
        return ingest.fetchall()
    finally:
        conn.close()
