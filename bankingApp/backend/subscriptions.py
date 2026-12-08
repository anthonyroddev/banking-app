#####SAMPLE LIST SO THE OPTION WORKS WITHOUT TYPING ANYTHING IN (edit to match your own)
def sampleSubscriptions(bank_acc):
    print("Sample subscriptions!")
    subscriptions = {
        "streaming": 15.49, "music": 10.99,
        "gym": 25.0, "cloud storage": 2.99}

    for key, value in subscriptions.items():
        print(f"{key}: {value}$.")
    
    total_cost = sum(subscriptions.values())
    bank_acc = bank_acc - total_cost
    return bank_acc


def Subscriptions(bank_acc):
    print("Subscriptions")

    num_subscriptions = input(f"How many subscriptions do you pay for?")
    num_subscriptions = int(num_subscriptions)


    if num_subscriptions > 0:
        subscriptions = []
        names = []
        cost = []
        total_cost = 0
        for i in range(num_subscriptions):
            name_sub = input("What is the name of the subscription you are paying for?: ")

            cost_sub = input("How much are you paying?: ")
            cost_sub = float(cost_sub)

            total_cost += cost_sub

            cost.append(cost_sub)
            names.append(name_sub)

            
            

        subscriptions.append((names, cost))

        names, cost = subscriptions[0]     
        combined = dict(zip(names, cost)) 

        sorted_combined = dict(sorted(combined.items(), key = lambda item: item[1], reverse=True))    
        print(sorted_combined)  

        for count, (names, total) in enumerate(sorted_combined.items(), start=1):
            print(f"{count}. {names}: {total}")

        bank_acc = bank_acc - total_cost
        return bank_acc 

    else:
        print("No subscriptions!")

    
