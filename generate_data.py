import pandas as pd
from datetime import datetime, timedelta
import random

# Define date range
start_date = datetime(2025, 1, 1)
end_date = datetime(2026, 4, 1)

# Define categories
categories = ["Food", "Transportation", "Entertainment", "Shopping", "Bills", "Healthcare", "Education"]

# Amount ranges by category
amount_ranges = {
    "Food": (15, 60),
    "Transportation": (20, 80),
    "Entertainment": (10, 100),
    "Shopping": (25, 200),
    "Bills": (50, 300),
    "Healthcare": (30, 150),
    "Education": (20, 120)
}

# Generate expenses for each day and each category
data = []
current_date = start_date

while current_date <= end_date:
    for category in categories:
        # Get amount range for this category
        min_amount, max_amount = amount_ranges[category]
        amount = round(random.uniform(min_amount, max_amount), 2)
        
        data.append([current_date.strftime("%Y-%m-%d"), category, amount])
    
    current_date += timedelta(days=1)

# Create DataFrame and save to CSV
df = pd.DataFrame(data, columns=["date", "category", "amount"])

# Save to CSV
df.to_csv("expenses.csv", index=False)

print(f"Generated {len(df)} expenses!")
print(f"Date range: {start_date.date()} to {end_date.date()}")
print(f"Total days: {(end_date - start_date).days + 1}")
print(f"Categories: {', '.join(categories)}")
print(f"\nFirst 10 entries:")
print(df.head(10))
print(f"\nLast 10 entries:")
print(df.tail(10))
print(f"\nSpending by Category:")
print(df.groupby("category")["amount"].agg(["count", "sum", "mean"]))
print(f"\nTotal Spending: ${df['amount'].sum():.2f}")
