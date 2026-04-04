from flask import Flask, render_template, request, redirect, url_for, flash
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime
import io
import base64

app = Flask(__name__)
app.secret_key = 'expense_tracker_secret_key'

FILE = "expenses.csv"

# Budget limits per category (in Rupees)
# Structure: {category: {'daily': amount, 'monthly': amount}}
BUDGET_LIMITS = {
    "Food": {"daily": 500, "monthly": 15000},
    "Transportation": {"daily": 800, "monthly": 24000},
    "Entertainment": {"daily": 1000, "monthly": 30000},
    "Shopping": {"daily": 1500, "monthly": 45000},
    "Bills": {"daily": 3000, "monthly": 90000},
    "Healthcare": {"daily": 1500, "monthly": 45000},
    "Education": {"daily": 1200, "monthly": 36000}
}

def ensure_csv_exists():
    """Create CSV file if it doesn't exist"""
    if not os.path.exists(FILE):
        df = pd.DataFrame(columns=["date", "category", "amount"])
        df.to_csv(FILE, index=False)

def check_daily_alerts(date, category, amount):
    """Check if daily spending in a category exceeds budget limit"""
    try:
        df = pd.read_csv(FILE)
        df['date'] = pd.to_datetime(df['date'])
        
        # Get spending for the specific date and category
        daily_spending = df[(df['date'] == pd.to_datetime(date)) & (df['category'] == category)]['amount'].sum()
        
        if category in BUDGET_LIMITS:
            daily_limit = BUDGET_LIMITS[category]['daily']
            if daily_spending > daily_limit:
                return {
                    'alert': True,
                    'message': f'Daily spending exceeded for {category}!',
                    'budget': daily_limit,
                    'spent': daily_spending,
                    'exceeded': daily_spending - daily_limit
                }
    except:
        pass
    return {'alert': False}

@app.route('/')
def index():
    """Home page with dashboard"""
    ensure_csv_exists()
    
    try:
        df = pd.read_csv(FILE)
        if df.empty:
            return render_template('index.html', 
                                 total_spending=0,
                                 category_totals={},
                                 recent_expenses=[],
                                 alerts=[])
        
        # Calculate totals
        total_spending = df['amount'].sum()
        category_totals = df.groupby('category')['amount'].sum().to_dict()
        
        # Get recent expenses (last 10)
        df['date'] = pd.to_datetime(df['date'])
        recent_expenses = df.sort_values('date', ascending=False).head(10).to_dict('records')
        
        # Check for alerts on recent dates (daily) and current month (monthly)
        alerts = []
        today = pd.Timestamp.now().date()
        recent_dates = df['date'].dt.date.unique()[:7]  # Last 7 days
        
        # Daily alerts
        for date in recent_dates:
            for category in BUDGET_LIMITS.keys():
                daily_spending = df[(df['date'].dt.date == date) & (df['category'] == category)]['amount'].sum()
                daily_limit = BUDGET_LIMITS[category]['daily']
                if daily_spending > daily_limit:
                    alerts.append({
                        'date': date.strftime('%Y-%m-%d'),
                        'category': category,
                        'spent': daily_spending,
                        'limit': daily_limit,
                        'exceeded': daily_spending - daily_limit,
                        'type': 'daily'
                    })
        
        # Monthly alerts
        current_month = today.replace(day=1)
        next_month = (current_month + pd.DateOffset(months=1)).replace(day=1)
        monthly_data = df[(df['date'] >= pd.Timestamp(current_month)) & (df['date'] < pd.Timestamp(next_month))]
        
        for category in BUDGET_LIMITS.keys():
            monthly_spending = monthly_data[monthly_data['category'] == category]['amount'].sum()
            monthly_limit = BUDGET_LIMITS[category]['monthly']
            if monthly_spending > monthly_limit:
                alerts.append({
                    'date': current_month.strftime('%Y-%m'),
                    'category': category,
                    'spent': monthly_spending,
                    'limit': monthly_limit,
                    'exceeded': monthly_spending - monthly_limit,
                    'type': 'monthly'
                })
        
        return render_template('index.html', 
                             total_spending=total_spending,
                             category_totals=category_totals,
                             recent_expenses=recent_expenses,
                             alerts=alerts,
                             BUDGET_LIMITS=BUDGET_LIMITS)
                             
    except Exception as e:
        return render_template('index.html', 
                             total_spending=0,
                             category_totals={},
                             recent_expenses=[],
                             alerts=[],
                             BUDGET_LIMITS=BUDGET_LIMITS)

@app.route('/add_expense', methods=['GET', 'POST'])
def add_expense():
    """Add new expense"""
    if request.method == 'POST':
        date = request.form['date']
        category = request.form['category']
        amount = float(request.form['amount'])
        
        # Add to CSV
        new_data = pd.DataFrame([[date, category, amount]], columns=["date", "category", "amount"])
        new_data.to_csv(FILE, mode='a', header=False, index=False)
        
        # Check for alerts
        alert = check_daily_alerts(date, category, amount)
        if alert['alert']:
            flash(f"⚠️ {alert['message']} (₹{alert['spent']:.2f} / ₹{alert['budget']:.2f})", 'warning')
        else:
            flash('Expense added successfully!', 'success')
        
        return redirect(url_for('index'))
    
    categories = list(BUDGET_LIMITS.keys())
    return render_template('add_expense.html', categories=categories, BUDGET_LIMITS=BUDGET_LIMITS)

@app.route('/delete_expense/<int:index>', methods=['POST'])
def delete_expense(index):
    """Delete an expense by index"""
    try:
        df = pd.read_csv(FILE)
        if 0 <= index < len(df):
            # Get the expense details before deleting for confirmation message
            deleted_expense = df.iloc[index]
            
            # Remove the expense
            df = df.drop(index)
            df.to_csv(FILE, index=False)
            
            flash(f'Expense deleted: {deleted_expense["category"]} - ₹{deleted_expense["amount"]:.2f} on {deleted_expense["date"]}', 'success')
        else:
            flash('Expense not found!', 'error')
    except Exception as e:
        flash('Error deleting expense!', 'error')
    
    return redirect(url_for('view_expenses'))

@app.route('/view_expenses')
def view_expenses():
    """View all expenses"""
    ensure_csv_exists()
    
    try:
        df = pd.read_csv(FILE)
        if df.empty:
            expenses = []
        else:
            df['date'] = pd.to_datetime(df['date'])
            # Add index column to track original positions
            df = df.reset_index()
            # Limit to last 100 expenses for performance but keep original indices
            expenses_df = df.sort_values('date', ascending=False).head(100).copy()
            total_expenses = len(df)
            total_amount = float(df['amount'].sum())
            
            # Convert to dict with index information
            expenses = []
            for _, row in expenses_df.iterrows():
                expense_dict = row.to_dict()
                expense_dict['original_index'] = int(expense_dict['index'])  # Store original index for deletion
                expense_dict['amount'] = float(expense_dict['amount'])
                expense_dict['date'] = expense_dict['date'].to_pydatetime() if hasattr(expense_dict['date'], 'to_pydatetime') else expense_dict['date']
                expenses.append(expense_dict)
    except:
        expenses = []
    
    return render_template('view_expenses.html', expenses=expenses, BUDGET_LIMITS=BUDGET_LIMITS, total_expenses=total_expenses, total_amount=total_amount)

@app.route('/daily_report', methods=['GET', 'POST'])
def daily_report():
    """Daily expenses report"""
    if request.method == 'POST':
        date = request.form['date']
        
        try:
            df = pd.read_csv(FILE)
            df['date'] = pd.to_datetime(df['date'])
            daily_data = df[df['date'].dt.date == pd.to_datetime(date).date()]
            
            if daily_data.empty:
                return render_template('daily_report.html', 
                                     date=date, 
                                     expenses=[], 
                                     category_summary=[],
                                     BUDGET_LIMITS=BUDGET_LIMITS)
            
            # Add original index information
            daily_data = daily_data.reset_index()
            expenses = []
            for _, row in daily_data.iterrows():
                expense_dict = row.to_dict()
                expense_dict['original_index'] = int(expense_dict['index'])  # Store original index for deletion
                expense_dict['amount'] = float(expense_dict['amount'])
                expense_dict['date'] = expense_dict['date'].to_pydatetime() if hasattr(expense_dict['date'], 'to_pydatetime') else expense_dict['date']
                expenses.append(expense_dict)
            
            # Category summary
            category_summary = []
            for category in BUDGET_LIMITS.keys():
                spending = float(daily_data[daily_data['category'] == category]['amount'].sum())
                if spending > 0:
                    limit = BUDGET_LIMITS[category]
                    percentage = (spending / limit) * 100
                    status = "OK" if spending <= limit else "EXCEEDED"
                    category_summary.append({
                        'category': category,
                        'spent': spending,
                        'limit': limit,
                        'percentage': percentage,
                        'status': status
                    })
            
            return render_template('daily_report.html', 
                                 date=date, 
                                 expenses=expenses, 
                                 category_summary=category_summary,
                                 BUDGET_LIMITS=BUDGET_LIMITS)
                                 
        except Exception as e:
            return render_template('daily_report.html', 
                                 date=date, 
                                 expenses=[], 
                                 category_summary=[],
                                 BUDGET_LIMITS=BUDGET_LIMITS)
    
    return render_template('daily_report.html', date=None, expenses=[], category_summary=[], BUDGET_LIMITS=BUDGET_LIMITS)

@app.route('/analytics')
def analytics():
    """Analytics and charts"""
    ensure_csv_exists()
    
    # Get the view type from query parameter (default to 'monthly')
    view_type = request.args.get('view', 'monthly')
    
    try:
        df = pd.read_csv(FILE)
        if df.empty:
            return render_template('analytics.html', chart_data=None, view_type=view_type)
        
        df['date'] = pd.to_datetime(df['date'])
        
        if view_type == 'daily':
            # Daily Analytics: Show only daily category spending line chart
            df['day'] = df['date'].dt.date
            daily_category_totals = df.groupby(['day', 'category'])['amount'].sum().unstack(fill_value=0)
            
            # Create daily category spending chart
            plt.figure(figsize=(12, 6))
            daily_category_totals.plot(kind='line', marker='o')
            plt.title('Daily Spending by Category')
            plt.xlabel('Date')
            plt.ylabel('Amount (₹)')
            plt.legend(title='Category', bbox_to_anchor=(1.05, 1), loc='upper left')
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            img = io.BytesIO()
            plt.savefig(img, format='png', bbox_inches='tight')
            img.seek(0)
            chart_data = base64.b64encode(img.getvalue()).decode()
            plt.close()
            
            # No second chart for daily view
            trend_data = None
            
            # Daily category totals for table
            category_totals = df.groupby('category')['amount'].sum().to_dict()
            
        else:  # monthly view
            # Monthly Analytics: Show only total spending by category bar chart
            category_totals = df.groupby('category')['amount'].sum()
            
            # Create bar chart
            plt.figure(figsize=(10, 6))
            category_totals.plot(kind='bar', color='skyblue')
            plt.title('Total Expenses by Category')
            plt.xlabel('Category')
            plt.ylabel('Amount (₹)')
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            img = io.BytesIO()
            plt.savefig(img, format='png', bbox_inches='tight')
            img.seek(0)
            chart_data = base64.b64encode(img.getvalue()).decode()
            plt.close()
            
            # No second chart for monthly view
            trend_data = None
            
            category_totals = category_totals.to_dict()
        
        return render_template('analytics.html', 
                             chart_data=chart_data, 
                             trend_data=trend_data,
                             category_totals=category_totals,
                             view_type=view_type,
                             BUDGET_LIMITS=BUDGET_LIMITS)
                             
    except Exception as e:
        return render_template('analytics.html', 
                             chart_data=None, 
                             view_type=view_type,
                             BUDGET_LIMITS=BUDGET_LIMITS)

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    """Budget settings"""
    if request.method == 'POST':
        for category in BUDGET_LIMITS.keys():
            daily_limit = request.form.get(f'daily_{category}')
            monthly_limit = request.form.get(f'monthly_{category}')
            
            if daily_limit and monthly_limit:
                try:
                    BUDGET_LIMITS[category]['daily'] = float(daily_limit)
                    BUDGET_LIMITS[category]['monthly'] = float(monthly_limit)
                except ValueError:
                    flash(f'Invalid limit values for {category}!', 'error')
                    return redirect(url_for('settings'))
        
        flash('Budget limits updated successfully!', 'success')
        return redirect(url_for('settings'))
    
    return render_template('settings.html', budget_limits=BUDGET_LIMITS)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)