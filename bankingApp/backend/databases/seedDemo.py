##Module imports
from datetime import date, timedelta
import random

##File imports
from ingestDB import *


#######FILLS AN EMPTY DATABASE WITH ~4 MONTHS OF MADE-UP CARD ACTIVITY (for demos and screenshots)
#######Simulates everyday use: weekly groceries, gas, eating out, monthly subscriptions, a trip,
#######monthly payments, a store card that gets paid off, and a credit limit increase.
#######Same random seed every run, so the demo always looks the same (dates end at today).
#######Keep demo data away from your real database by pointing INGEST_DB_PATH at a new file:
#######   PowerShell:  $env:INGEST_DB_PATH = "demo.db"; python seedDemo.py
#######   bash:        INGEST_DB_PATH=demo.db python seedDemo.py

DAYS = 120

###(card name, opening debt, credit limit)
CARDS = [
    ("Everyday Cashback", 420.00, 3000),
    ("Travel Rewards", 1180.00, 8000),
    ("Student Card", 95.00, 1000),
    ("Retail Store Card", 150.00, 500),
]


#####EVERY DEMO EVENT AS (days after start, kind, card, value, description)
def demoEvents():
    rng = random.Random(42)
    events = []

    def spend(day, card, low, high, desc):
        if 0 < day <= DAYS:
            events.append((day, "spend", card, round(rng.uniform(low, high), 2), desc))

    ###Weekly groceries and gas every ~10 days on the cashback card
    for day in range(3, DAYS, 7):
        spend(day + rng.choice([-1, 0, 1]), "Everyday Cashback", 55, 140, "Groceries")

    for day in range(5, DAYS, 10):
        spend(day + rng.choice([0, 1, 2]), "Everyday Cashback", 32, 58, "Gas")

    ###Eating out a couple of times a week, mostly on the cashback card
    for day in range(1, DAYS):
        if rng.random() < 0.38:
            card = rng.choice(["Everyday Cashback", "Everyday Cashback", "Travel Rewards"])
            spend(day, card, 9, 48, "Food")

    ###Monthly subscriptions and the odd night out on the student card
    for day in range(8, DAYS, 30):
        events.append((day, "spend", "Student Card", 15.49, "Subscriptions"))
        events.append((day + 9, "spend", "Student Card", 10.99, "Subscriptions"))

    for day in range(1, DAYS):
        if rng.random() < 0.07:
            spend(day, "Student Card", 18, 75, "Entertainment")

    ###Occasional shopping
    for day in range(1, DAYS):
        if rng.random() < 0.06:
            spend(day, rng.choice(["Everyday Cashback", "Travel Rewards"]), 20, 140, "Shopping")

    ###A trip in month two (flight, hotel, meals) and a weekend away in month four
    events += [
        (48, "spend", "Travel Rewards", 412.60, "Travel"),
        (55, "spend", "Travel Rewards", 386.25, "Travel"),
        (56, "spend", "Travel Rewards", 64.80, "Food"),
        (57, "spend", "Travel Rewards", 52.15, "Food"),
        (101, "spend", "Travel Rewards", 214.00, "Travel"),
    ]

    ###Monthly payments: 90% of the cashback card, a fixed $400 on travel, student card in full
    ###(the last one lands a few weeks before today, so the demo ends mid-cycle with some debt)
    for day in range(12, DAYS, 30):
        events.append((day, "pay_part", "Everyday Cashback", 0.9, None))
        events.append((day + 1, "pay", "Travel Rewards", 400.00, None))
        events.append((day + 2, "pay_full", "Student Card", None, None))

    ###Store card gets paid off and never used again, cashback card gets a limit increase
    events.append((18, "pay_full", "Retail Store Card", None, None))
    events.append((70, "limit", "Everyday Cashback", 4500, None))

    ###Rows are a running ledger, so they have to go in by date
    return sorted(events, key=lambda event: event[0])


#####CURRENT DEBT ON ONE CARD
def currentDebt(card_name):
    for CCard, total, CLimit, utilization in latestCardData():
        if CCard == card_name:
            return total or 0

    return 0


def seedDemo():
    createTable()
    addPaymentColumn()
    createCardsTable()

    if allRows():
        print("Database already has rows, not adding demo data.")
        print("Point INGEST_DB_PATH at a new file to seed a separate demo database.")
        return

    start = date.today() - timedelta(days=DAYS)

    for name, debt, limit in CARDS:
        util = round((debt / limit) * 100, 2)
        intake(name, limit)
        initTable(start, debt, name, util, "Opening balance", debt, limit)

    for offset, kind, card_name, value, desc in demoEvents():
        day = start + timedelta(days=offset)

        if kind == "spend":
            todaySpending(day, value, card_name, desc)

        elif kind == "pay":
            cardPaymentsUpdate(day, value, card_name)

        elif kind in ("pay_full", "pay_part"):
            ###Payment depends on the balance at that point, so look it up first
            share = 1 if kind == "pay_full" else value
            payment = round(currentDebt(card_name) * share, 2)

            if payment > 0:
                cardPaymentsUpdate(day, payment, card_name)

        elif kind == "limit":
            modifyLimitTable(card_name, value)

    print(f"Demo data added: {len(allRows())} rows from {start} to {date.today()}")
    for CCard, total, CLimit, utilization in latestCardData():
        print(f"Credit Card: {CCard} | Total Debt: ${total} | Credit Limit: ${CLimit} | Utilization: {utilization}%")


if __name__ == "__main__":
    seedDemo()
