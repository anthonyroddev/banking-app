##Module imports
import datetime
from pathlib import Path
import sys

from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

##Folder path so ingestDB.py can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent / "databases"))

##File imports
from ingestDB import *


createTable()
addPaymentColumn()
createCardsTable()


app = FastAPI()

###Lets the React page (vite dev server, any local port) call this API
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)


############REQUEST BODIES####################
class Spending(BaseModel):
    date: datetime.date
    amount: float
    card_name: str
    desc: str = ""

class Payment(BaseModel):
    date: datetime.date
    payment: float
    card_name: str

class NewCard(BaseModel):
    date: datetime.date
    card_name: str
    debt: float
    credit_limit: float
    desc: str = ""

class RowUpdate(BaseModel):
    amount: float | None = None
    date: datetime.date | None = None
    desc: str | None = None

class LimitUpdate(BaseModel):
    credit_limit: float
############REQUEST BODIES END####################


###Turns the ValueErrors raised in ingestDB.py into a 400 the page can show
def runDB(func, *args):
    try:
        return func(*args)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


############READ ENDPOINTS####################
#####OPTION 0
@app.get("/rows")
def list_rows():
    all_rows = allRows()
    return [
        {"id": id, "date": date, "CCard": CCard, "amount": amount, "payment": payment,
         "total": total, "CLimit": CLimit, "utilization": utilization, "desc": desc}
        for id, date, CCard, amount, payment, total, CLimit, utilization, desc in all_rows
    ]


#####CARD DROPDOWNS / DEBT / UTILIZATION
@app.get("/cards")
def list_cards():
    all_rows = latestCardData()
    return [
        {"CCard": CCard, "total": total, "CLimit": CLimit, "utilization": utilization}
        for CCard, total, CLimit, utilization in all_rows
    ]


#####OPTION 5 TOTAL SPENDING
@app.get("/spending/per-card")
def spending_per_card():
    all_rows = spendingPerCard()
    return [{"CCard": CCard, "amount": amount} for CCard, amount in all_rows]


#####OPTION 5 SPENDING BETWEEN DATES
@app.get("/spending/range")
def spending_range(start: datetime.date, end: datetime.date):
    earliest_date = min(start, end)
    latest_date = max(start, end)

    all_rows = chartData(earliest_date, latest_date)
    return [{"date": day, "amount": amount} for day, amount in all_rows]
############READ ENDPOINTS END####################


############WRITE ENDPOINTS####################
#####OPTION 1
@app.post("/spending", status_code=204)
def add_spending(body: Spending):
    runDB(todaySpending, body.date, body.amount, body.card_name, body.desc)


#####OPTION 2
@app.post("/payments", status_code=204)
def add_payment(body: Payment):
    runDB(cardPaymentsUpdate, body.date, body.payment, body.card_name)


#####OPTION 4 (same steps as creditCardInit in ingest.py)
@app.post("/cards", status_code=204)
def add_card(body: NewCard):
    if body.credit_limit <= 0:
        raise HTTPException(status_code=400, detail="Credit limit must be greater than 0")

    util = round((body.debt / body.credit_limit) * 100, 2)

    intake(body.card_name, body.credit_limit)
    initTable(body.date, body.debt, body.card_name, util, body.desc, body.debt, body.credit_limit)


#####OPTION 3 EXPENSE / DATE / DESCRIPTION
@app.patch("/rows/{row_id}", status_code=204)
def modify_row(row_id: int, body: RowUpdate):
    if body.amount is not None:
        runDB(modifyExpensesFunc, row_id, body.amount)

    if body.date is not None:
        runDB(modifyDateTable, body.date, row_id)

    if body.desc is not None:
        runDB(modifyDescTable, row_id, body.desc)


#####OPTION 3 LIMIT
@app.patch("/cards/{card_name}/limit", status_code=204)
def modify_limit(card_name: str, body: LimitUpdate):
    runDB(modifyLimitTable, card_name, body.credit_limit)
############WRITE ENDPOINTS END####################


############DELETE ENDPOINTS####################
#####OPTION 0 DELETE ONE ROW (totals for that card get recalculated)
@app.delete("/rows/{row_id}", status_code=204)
def delete_row(row_id: int):
    runDB(removeTable, row_id)


#####OPTION 0 DELETE ALL ROWS
@app.delete("/rows", status_code=204)
def delete_all_rows():
    removeAllRows()
############DELETE ENDPOINTS END####################
