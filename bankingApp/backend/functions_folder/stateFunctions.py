##Function for when in debt
def debtState(total_amount, card_debt):
    print("In the debt state!\n")

    debt_rate = .70
    fun_rate = .15
    savings_rate = .15


    debt_payment = round(total_amount * debt_rate, 2)

    ###Never pay more than what is owed
    if debt_payment >= card_debt:
        print(f"Pay this amount towards your debt: {round(card_debt, 2)}$.")
        print("No debt leftover!")
    else:
        debt_leftover = round(card_debt - debt_payment, 2)
        print(f"Pay this amount towards your debt: {debt_payment}$.")
        print(f"Debt leftover after payment: {debt_leftover}$.")


    fun_amount = total_amount * fun_rate
    print(f"Amount of money left for pleasure: {fun_amount}$.")

    savings_amount = total_amount * savings_rate
    print(f"Amount of money towards savings {savings_amount}$.")


##Function if bank account balance is less than 100$
def savingsState(total_amount):
    print("In the savings state!\n")

    savings_rate = .40
    fun_rate = .10
    bank_rate = .50

    savings_amount = total_amount * savings_rate
    print(f"Amount of money for savings: {savings_amount}$.")

    fun_amount = total_amount * fun_rate
    print(f"Amount of money left for pleasure: {fun_amount}$.")

    bank_amount = total_amount * bank_rate
    print(f"Amount of money to put into the bank: {bank_amount}$.")


##Function for when no debt is present
def normalState(total_amount):
    print("In the normal state!\n")

    savings_rate = .50
    fun_rate = .25
    misc_rate = .25

    print("No debt collected")

    savings_amount = total_amount * savings_rate
    print(f"Amount of money for savings: {savings_amount}$.")

    fun_amount = total_amount * fun_rate
    print(f"Amount of money left for pleasure: {fun_amount}$.")

    misc_amount = total_amount * misc_rate
    print(f"Amount of money leftover: {misc_amount}$.")


##Function for when there is a target to save up for
def targetState(total_amount):
    print("In the target state!\n")

    savings_rate = .40
    fun_rate = .20
    target_rate = .40

    savings_amount = total_amount * savings_rate
    print(f"Amount of money for savings: {savings_amount}$.")

    fun_amount = total_amount * fun_rate
    print(f"Amount of money left for pleasure: {fun_amount}$.")

    target_amount = total_amount * target_rate
    print(f"Amount of money leftover: {target_amount}$.")


