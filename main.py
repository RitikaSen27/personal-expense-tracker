# Personal Expense Tracker
# Main application file with daily alerts
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime

FILE = "expenses.csv"

# Budget limits per category (in Rupees)
BUDGET_LIMITS = {
    "Food": 500,
    "Transportation": 800,
    "Entertainment": 1000,
    "Shopping": 1500,
    "Bills": 3000,
    "Healthcare": 1500,
    "Education": 1200
}

def check_daily_alerts(date, category, amount):
    """Check if daily spending in a category exceeds budget limit"""
    df = pd.read_csv(FILE)
    df['date'] = pd.to_datetime(df['date'])
    
    # Get spending for the specific date and category
    daily_spending = df[(df['date'] == pd.to_datetime(date)) & (df['category'] == category)]['amount'].sum()
    
    if category in BUDGET_LIMITS:
        limit = BUDGET_LIMITS[category]
        if daily_spending > limit:
            print(f"\n⚠️  ALERT! Daily spending exceeded for {category}!")
            print(f"   Budget: ₹{limit:.2f}")
            print(f"   Spent today: ₹{daily_spending:.2f}")
            print(f"   Exceeded by: ₹{daily_spending - limit:.2f}\n")

def add_expense():
    date = input("Enter date (YYYY-MM-DD): ")
    category = input("Enter category: ")
    amount = float(input("Enter amount: "))

    new_data = pd.DataFrame([[date, category, amount]], columns=["date", "category", "amount"])
    new_data.to_csv(FILE, mode='a', header=False, index=False)
    print("Expense added!")
    
    # Check for alerts
    check_daily_alerts(date, category, amount)

def view_expenses():
    df = pd.read_csv(FILE)
    print("\nAll Expenses:")
    print(df)

def daily_expenses():
    """View expenses for a specific day"""
    date = input("Enter date (YYYY-MM-DD): ")
    df = pd.read_csv(FILE)
    daily_data = df[df['date'] == date]
    
    if daily_data.empty:
        print(f"No expenses found for {date}")
        return
    
    print(f"\nExpenses for {date}:")
    print(daily_data)
    
    # Show daily totals by category
    print(f"\nDaily Summary by Category:")
    category_totals = daily_data.groupby('category')['amount'].sum()
    
    for category, total in category_totals.items():
        limit = BUDGET_LIMITS.get(category, "N/A")
        if limit != "N/A":
            status = "✓" if total <= limit else "✗ OVER"
            print(f"  {category}: ₹{total:.2f} / ₹{limit:.2f} {status}")
        else:
            print(f"  {category}: ₹{total:.2f}")

def category_daily_summary():
    """View daily spending for each category"""
    df = pd.read_csv(FILE)
    df['date'] = pd.to_datetime(df['date'])
    
    today = input("Enter date (YYYY-MM-DD): ")
    today_data = df[df['date'] == pd.to_datetime(today)]
    
    if today_data.empty:
        print(f"No expenses found for {today}")
        return
    
    print(f"\nDaily Spending Summary for {today}:")
    print("-" * 60)
    
    for category in BUDGET_LIMITS.keys():
        spending = today_data[today_data['category'] == category]['amount'].sum()
        limit = BUDGET_LIMITS[category]
        
        if spending > 0:
            percentage = (spending / limit) * 100
            status = "✓ OK" if spending <= limit else "✗ EXCEEDED"
            print(f"{category:15} | Spent: ₹{spending:7.2f} | Limit: ₹{limit:7.2f} | {percentage:6.1f}% | {status}")

def total_spending():
    df = pd.read_csv(FILE)
    print("Total Spending:", df["amount"].sum())

def category_analysis():
    df = pd.read_csv(FILE)
    print("\nSpending by Category:")
    print(df.groupby("category")["amount"].sum())

def plot_expenses():
    df = pd.read_csv(FILE)
    category_sum = df.groupby("category")["amount"].sum()
    category_sum.plot(kind='bar')
    plt.title("Expenses by Category")
    plt.xlabel("Category")
    plt.ylabel("Amount")
    plt.show()

def set_budget_limits():
    """Set custom budget limits"""
    print("\nCurrent Budget Limits:")
    for cat, limit in BUDGET_LIMITS.items():
        print(f"  {cat}: ₹{limit}")
    
    category = input("\nEnter category to modify: ")
    if category in BUDGET_LIMITS:
        new_limit = float(input(f"Enter new limit for {category}: "))
        BUDGET_LIMITS[category] = new_limit
        print(f"Budget limit for {category} updated to ₹{new_limit:.2f}")
    else:
        print("Category not found!")

def menu():
    while True:
        print("\n" + "="*50)
        print("   PERSONAL EXPENSE TRACKER")
        print("="*50)
        print("1. Add Expense")
        print("2. View All Expenses")
        print("3. Daily Expenses Report")
        print("4. Daily Category Summary")
        print("5. Total Spending")
        print("6. Category Analysis")
        print("7. Plot Graph")
        print("8. Set Budget Limits")
        print("9. Exit")
        print("="*50)

        choice = input("Choose: ")

        if choice == "1":
            add_expense()
        elif choice == "2":
            view_expenses()
        elif choice == "3":
            daily_expenses()
        elif choice == "4":
            category_daily_summary()
        elif choice == "5":
            total_spending()
        elif choice == "6":
            category_analysis()
        elif choice == "7":
            plot_expenses()
        elif choice == "8":
            set_budget_limits()
        elif choice == "9":
            print("Thank you for using Expense Tracker!")
            break
        else:
            print("Invalid choice")

if __name__ == "__main__":
    menu()