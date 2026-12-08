import sqlite3
from datetime import date

import pytest


############NEW CARDS / SPENDING####################
def test_new_card_starts_with_its_debt(db, add_card, card_state):
    add_card("Travel", 500, 2000)

    assert card_state("Travel") == (500, 2000, 25.0)


def test_spending_adds_to_debt_and_utilization(db, add_card, card_state):
    add_card("Travel", 500, 2000)

    db.todaySpending("2026-11-02", 250, "Travel", "Food")

    assert card_state("Travel") == (750, 2000, 37.5)


def test_spending_on_unknown_card_is_rejected(db):
    with pytest.raises(ValueError):
        db.todaySpending("2026-11-02", 10, "Nope", "Food")


def test_cards_are_tracked_separately(db, add_card, card_state):
    add_card("Travel", 500, 2000)
    add_card("Cashback", 100, 1000)

    db.todaySpending("2026-11-02", 50, "Cashback", "Food")

    assert card_state("Travel")[0] == 500
    assert card_state("Cashback")[0] == 150
############NEW CARDS / SPENDING END####################


############PAYMENTS####################
def test_payment_lowers_debt_and_utilization(db, add_card, card_state):
    add_card("Travel", 500, 2000)

    db.cardPaymentsUpdate("2026-11-03", 200, "Travel")

    assert card_state("Travel") == (300, 2000, 15.0)


def test_two_payments_in_a_row_both_count(db, add_card, card_state):
    ###Regression: payments used to stop working on the second try
    add_card("Travel", 500, 2000)

    db.cardPaymentsUpdate("2026-11-03", 100, "Travel")
    db.cardPaymentsUpdate("2026-11-03", 50.25, "Travel")

    assert card_state("Travel")[0] == 349.75


def test_payment_row_records_the_amount_paid(db, add_card):
    add_card("Travel", 500, 2000)

    db.cardPaymentsUpdate("2026-11-03", 120, "Travel")

    newest = db.allRows()[0]
    id, day, CCard, amount, payment, total, CLimit, utilization, desc = newest
    assert (amount, payment, total) == (0, 120, 380)


def test_payment_on_unknown_card_is_rejected(db):
    with pytest.raises(ValueError):
        db.cardPaymentsUpdate("2026-11-03", 10, "Nope")
############PAYMENTS END####################


############EDITS / DELETES (running totals must stay correct)####################
def test_editing_an_old_expense_carries_forward(db, add_card, card_state):
    add_card("Travel", 100, 1000)
    db.todaySpending("2026-11-02", 50, "Travel", "Food")
    db.todaySpending("2026-11-03", 25, "Travel", "Misc")
    db.cardPaymentsUpdate("2026-11-04", 30, "Travel")

    first_spend_id = sorted(row[0] for row in db.allRows())[1]
    db.modifyExpensesFunc(first_spend_id, 80)

    ###100 + 80 + 25 - 30
    assert card_state("Travel") == (175, 1000, 17.5)


def test_deleting_a_row_recalculates_the_card(db, add_card, card_state):
    add_card("Travel", 100, 1000)
    db.todaySpending("2026-11-02", 50, "Travel", "Food")
    db.cardPaymentsUpdate("2026-11-03", 30, "Travel")

    spend_id = sorted(row[0] for row in db.allRows())[1]
    db.removeTable(spend_id)

    assert card_state("Travel")[0] == 70


def test_deleting_one_card_row_leaves_other_cards_alone(db, add_card, card_state):
    add_card("Travel", 100, 1000)
    add_card("Cashback", 40, 500)
    db.todaySpending("2026-11-02", 50, "Travel", "Food")

    newest_id = db.allRows()[0][0]
    db.removeTable(newest_id)

    assert card_state("Travel")[0] == 100
    assert card_state("Cashback")[0] == 40


def test_editing_or_deleting_a_missing_row_is_rejected(db):
    with pytest.raises(ValueError):
        db.modifyExpensesFunc(999, 10)

    with pytest.raises(ValueError):
        db.removeTable(999)

    with pytest.raises(ValueError):
        db.modifyDescTable(999, "Food")


def test_remove_all_rows_reports_how_many(db, add_card):
    add_card("Travel", 100, 1000)
    db.todaySpending("2026-11-02", 50, "Travel", "Food")

    assert db.removeAllRows() == 2
    assert db.allRows() == []
############EDITS / DELETES END####################


############CREDIT LIMIT####################
def test_limit_change_updates_utilization(db, add_card, card_state):
    add_card("Travel", 500, 2000)

    db.modifyLimitTable("Travel", 5000)

    assert card_state("Travel") == (500, 5000, 10.0)


def test_spending_after_limit_change_uses_new_limit(db, add_card, card_state):
    add_card("Travel", 500, 2000)
    db.modifyLimitTable("Travel", 5000)

    db.todaySpending("2026-11-02", 500, "Travel", "Food")

    assert card_state("Travel") == (1000, 5000, 20.0)


def test_limit_change_on_unknown_card_is_rejected(db):
    with pytest.raises(ValueError):
        db.modifyLimitTable("Nope", 1000)
############CREDIT LIMIT END####################


############CHART DATA####################
def test_chart_data_fills_days_with_no_spending(db, add_card):
    add_card("Travel", 0, 1000, day="2026-10-31")
    db.todaySpending("2026-11-01", 20, "Travel", "Food")
    db.todaySpending("2026-11-01", 5, "Travel", "Food")
    db.todaySpending("2026-11-03", 10, "Travel", "Misc")

    rows = db.chartData(date(2026, 11, 1), date(2026, 11, 3))

    assert rows == [("2026-11-01", 25), ("2026-11-02", 0), ("2026-11-03", 10)]


def test_payments_do_not_count_as_spending(db, add_card):
    add_card("Travel", 0, 1000, day="2026-10-31")
    db.todaySpending("2026-11-01", 20, "Travel", "Food")
    db.cardPaymentsUpdate("2026-11-01", 15, "Travel")

    assert db.chartData(date(2026, 11, 1), date(2026, 11, 1)) == [("2026-11-01", 20)]
    assert db.spendingPerCard() == [("Travel", 20)]
############CHART DATA END####################


############MIGRATION FOR OLDER DATABASES####################
def test_add_payment_column_backfills_old_payment_rows(db, card_state):
    ###Build a database the way it looked before the payment column existed
    conn = sqlite3.connect(db.DB_PATH)
    try:
        with conn:
            conn.execute("DROP TABLE ingest")
            conn.execute("""
                        CREATE TABLE ingest(
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT, CCard TEXT, amount REAL DEFAULT 0, total REAL DEFAULT 0,
                        CLimit REAL DEFAULT 0, utilization REAL DEFAULT 0, desc TEXT DEFAULT NULL)
                        """)
            conn.executemany(
                "INSERT INTO ingest (date, CCard, amount, total, CLimit) VALUES (?, ?, ?, ?, ?)",
                [("2026-10-01", "Travel", 100, 100, 1000),
                 ("2026-10-02", "Travel", 50, 150, 1000),
                 ("2026-10-03", "Travel", 0, 120, 1000)],   ###a $30 payment, only visible in total
            )
    finally:
        conn.close()

    db.addPaymentColumn()

    payments = [row[4] for row in sorted(db.allRows())]
    assert payments == [0, 0, 30]

    ###Rebuilding totals from amount/payment must give the same answer as before
    db.recalculateCard("Travel")
    assert card_state("Travel")[0] == 120


def test_add_payment_column_is_safe_to_run_twice(db, add_card, card_state):
    add_card("Travel", 100, 1000)
    db.cardPaymentsUpdate("2026-11-02", 40, "Travel")

    db.addPaymentColumn()

    assert card_state("Travel")[0] == 60
############MIGRATION END####################
