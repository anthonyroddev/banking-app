import matplotlib.pyplot as plt

####Pie Plot for debt, showcasing which CC has the majority of debt
def piePlotDebt(credit_card_names, credit_debt):
    fig, ax = plt.subplots()
    ax.pie(credit_debt, labels=credit_card_names, autopct="%1.1f%%")

    plt.title("Debt Distribution")
    plt.show()

###Line plot for total spending between two dates
def linePlotTotalSpending(dates, amounts, date1, date2):
    plt.plot(dates, amounts, color="blue", marker="o")
    plt.xlabel("Dates")
    plt.ylabel("Total Spending ($)")
    plt.title(f"Total Spending between {date1} and {date2}")

    plt.show()

####Bar Plot for total spending on each CC
def barPlotSpending(credit_card_names, card_spending):
    fig, ax = plt.subplots()
    ax.bar(credit_card_names, card_spending, color = "blue", edgecolor="black")

    plt.title("Total Spending Per Card")
    plt.xlabel("Credit Cards Names")
    plt.ylabel("Total Spending ($)")
    plt.show()

####Bar Plot for current utilization on each CC
def barPlotUtilization(credit_card_names, card_utilization):
    fig, ax = plt.subplots()
    ax.bar(credit_card_names, card_utilization, color = "blue", edgecolor="black")

    plt.title("Utilization Per Card")
    plt.xlabel("Credit Cards Names")
    plt.ylabel("Utilization (%)")
    plt.show()