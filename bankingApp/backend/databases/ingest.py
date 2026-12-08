##Module imports
from datetime import date, datetime
from pathlib import Path
import sys

##Folder path so files in backend/ can be imported
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

##File imports
from ingestDB import *
from functions_folder.graphPlots import piePlotDebt, barPlotSpending, barPlotUtilization, linePlotTotalSpending
from functions_folder.stateFunctions import debtState, savingsState, normalState, targetState
from subscriptions import sampleSubscriptions, Subscriptions


createTable()
addPaymentColumn()
createCardsTable()

today = date.today()
bank_acc = float(input("Bank account total: $"))


confirmation = ["Yes", "yes", "Y", "y", "C", "c"]
rejection = ["No", "no", "N", "n", "R", "r"]


#####ASKS WHETHER TO KEEP GOING (used by the repeat loops)
def loop_prompt():
    loop_prompt = input("Continue...? (Y/N)")

    if loop_prompt in confirmation:
        loop = True
    else:
        loop = False

    return loop


#####OPTION 0 FUNC
def databaseModifications():
    print("---Database Modifications---")
    user_input = int(input("""
1. Print Database
2. Delete Row
3. Delete All Rows
"""))

    if user_input == 1:
        print("Print Database!\n")
        printTable()

    elif user_input == 2:
        print("Delete Row!\n")
        printTable()
        row_id = int(input("Which row would you like to delete?"))
        delete_prompt = input(f"Delete row {row_id}? (Y/N)")

        if delete_prompt in confirmation:
            removeTable(row_id)
            printTable()

    elif user_input == 3:
        print("Delete All Rows!\n")
        delete_prompt = input("Delete ALL rows? (Y/N)")

        ###Second confirmation since this wipes every row
        if delete_prompt in confirmation:
            second_prompt = input("This can't be undone. Are you sure? (Y/N)")

            if second_prompt in confirmation:
                deleted = removeAllRows()
                print(f"{deleted} rows deleted!")

    else:
        print("No valid response!")


#####OPTION 1 FUNC
def cardSpending():
    loop = True
    while loop:
        expense = float(input("How much was spent today?: $"))
        print("\n")
        printCardNames()
        card_name = input("Which card?\n")

        desc = input("Purchase description (Food/Entertainment/Misc/Etc): ")

        today_prompt = input("Was today? (Y/N)")
        if today_prompt in confirmation:
            #creditCardPayments(today, expense, card_name, desc)
            todaySpending(today, expense, card_name, desc)
            printTable()

        loop = loop_prompt()


#####OPTION 2 FUNC
def cardPayments():
    loop = True
    while loop:
        payment_intake = float(input("Amount Paid off?: $"))
        print("\n")
        printCardNames()
        card_name = input("Which card?\n")

        today_prompt = input("Was today? (Y/N)")
        if today_prompt in confirmation:
            cardPaymentsUpdate(today, payment_intake, card_name)
            printTable()

        loop = loop_prompt()

#####OPTION 3 FUNC
def cardModification():
    print("---Card Modification---")
    user_input = int(input("""
1. Expense Modification
2. Date Modification
3. Date & Expense Modification
4. Description Modification
5. Limit Modification
"""))

    if user_input == 1:
        print("Expense Modification!\n")
        printTable()
        row_id = int(input("Which row would you like to modify?"))
        expense_update = float(input("What would you like to update amount to?: $\n"))
        modifyExpensesFunc(row_id, expense_update)
        printTable()

    elif user_input == 2:
        print("Date Modification!\n")
        printTable()
        row_id = int(input("Which row would you like to modify?"))
        date_intake = input("What would you like to update date to? (YYYY-MM-DD): ")
        date_update = datetime.strptime(date_intake, "%Y-%m-%d").date()
        modifyDateTable(date_update, row_id)
        printTable()

    elif user_input == 3:
        print("Date & Expense Modification!\n")
        printTable()
        row_id = int(input("Which row would you like to modify?"))
        date_intake = input("What would you like to update date to? (YYYY-MM-DD): ")
        date_update = datetime.strptime(date_intake, "%Y-%m-%d").date()
        expense_update = float(input("What would you like to update amount to?: $\n"))
        modifyExpensesFunc(row_id, expense_update)
        modifyDateTable(date_update, row_id)
        printTable()

    elif user_input == 4:
        print("Description Modification!\n")
        printTable()
        row_id = int(input("Which row would you like to modify?"))
        desc_update = input("What would you like to update description to? (Food/Entertainment/Misc/Etc): ")
        modifyDescTable(row_id, desc_update)
        printTable()

    elif user_input == 5:
        print("Limit Modification!\n")
        printCardNames()
        card_name = input("Which card?\n")
        limit_update = float(input("What would you like to update limit to?: $\n"))
        modifyLimitTable(card_name, limit_update)
        printCardNames()

    else:
        print("No valid response!")


#####OPTION 4 FUNC
def creditCardInit():
    name = input("Credit card name?:")
    debt = float(input("Current card debt?: $"))
    limit = float(input("Current card limit?: $"))

    util = round((debt / limit) * 100,2)

    total = debt

    print(f"Utilization: {util}%")

    desc = input("Purchase description (Food/Entertainment/Misc/Etc): ")

    intake(name, limit)
    initTable(today, debt, name, util, desc, total, limit)
    printTable()


#####OPTION 5 FUNC
def Visualization():
    print("Visualization!")
    print("Input Choice:\n")

    choice = int(input("""
1.Credit Card Spending History
2.Debt
3.Utilization

"""))



    if choice == 1:
        print("---Credit Card Spending History---")
        history_choice = int(input("""
1.Total Spending
2.Spending Between Two Dates (Line Plot)
"""))

        if history_choice == 1:
            all_rows = spendingPerCard()

            for CCard, amount in all_rows:
                print(f"Credit Card: {CCard} | Total Spending: ${amount}")

            names = [row[0] for row in all_rows]
            spending = [row[1] for row in all_rows]
            barPlotSpending(names, spending)

        elif history_choice == 2:
            print("Dates Intake")
            date1_intake = input("First Date (YYYY-MM-DD): ")
            date1 = datetime.strptime(date1_intake, "%Y-%m-%d").date()

            date2_intake = input("Second Date (YYYY-MM-DD): ")
            date2 = datetime.strptime(date2_intake, "%Y-%m-%d").date()

            earliest_date = min(date1, date2)
            latest_date = max(date1, date2)

            delta = (latest_date - earliest_date).days
            print(f"Number of days between {earliest_date} and {latest_date}: {delta} Days.")

            all_rows = chartData(earliest_date, latest_date)

            ###Every day comes back (0 if nothing was spent), so check for any spending instead of any rows
            if not any(amount for day, amount in all_rows):
                print("No spending recorded between those dates!")
            else:
                dates = [date.fromisoformat(row[0]) for row in all_rows]
                amounts = [row[1] for row in all_rows]
                linePlotTotalSpending(dates, amounts, earliest_date, latest_date)

        else:
            print("No valid response!")


    elif choice == 2:
        print("---Debt---")
        all_rows = latestCardData()

        for CCard, total, CLimit, utilization in all_rows:
            print(f"Credit Card: {CCard} | Total Debt: ${total}")

        ###Pie chart can only show cards that still have debt
        debt_rows = [row for row in all_rows if row[1] and row[1] > 0]

        if not debt_rows:
            print("No debt!")
        else:
            names = [row[0] for row in debt_rows]
            debt = [row[1] for row in debt_rows]
            piePlotDebt(names, debt)

    elif choice == 3:
        print("---Utilization---")
        all_rows = latestCardData()

        for CCard, total, CLimit, utilization in all_rows:
            print(f"Credit Card: {CCard} | Utilization: {utilization}% | Credit Limit: ${CLimit}")

        names = [row[0] for row in all_rows]
        utilization = [row[3] for row in all_rows]
        barPlotUtilization(names, utilization)

    else:
        print("No valid response!")


#####OPTION 6 FUNC
def subscriptionsMenu():
    print("---Subscriptions---")
    user_input = int(input("""
1. Sample Subscriptions
2. Input Subscriptions
"""))

    remaining = None

    if user_input == 1:
        remaining = sampleSubscriptions(bank_acc)

    elif user_input == 2:
        remaining = Subscriptions(bank_acc)

    else:
        print("No valid response!")

    if remaining is not None:
        print(f"Bank account after subscriptions: ${round(remaining, 2)}")


#####OPTION 7 FUNC
def financialState():
    print("---Financial State---")
    all_rows = latestCardData()

    card_debt = sum(total for CCard, total, CLimit, utilization in all_rows if total and total > 0)
    print(f"Bank account total: ${bank_acc} | Total card debt: ${card_debt}\n")

    if card_debt > 0:
        debtState(bank_acc, card_debt)

    elif bank_acc < 100:
        savingsState(bank_acc)

    else:
        target_prompt = input("Saving up for a target? (Y/N)")

        if target_prompt in confirmation:
            targetState(bank_acc)
        else:
            normalState(bank_acc)



####MAIN MENU
print("Please select an option (0-7).")
user_prompt = int(input("""
0. Database Modifications
1. Card Spending Updates
2. Card Payment Updates
3. Card Modification
4. New Credit Card
5. Visualizations
6. Subscription
7. Financial State
"""))



##DATABASE MODIFICATIONS
if user_prompt == 0:
    databaseModifications()

##CARD SPENDING UPDATES
elif user_prompt == 1:
    cardSpending()

##CARD PAYMENT UPDATES
elif user_prompt == 2:
    cardPayments()

##Card Modification
elif user_prompt == 3:
    cardModification()

##New Credit Card
elif user_prompt == 4:
    creditCardInit()

##Visualizations
elif user_prompt == 5:
    Visualization()

##Subscription
elif user_prompt == 6:
    subscriptionsMenu()

##Financial State
elif user_prompt == 7:
    financialState()

else:
    print("No valid response!")




print("END...")


