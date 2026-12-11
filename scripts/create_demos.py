from pathlib import Path
import pandas as pd


def create(root='demo_data'):
    root = Path(root)
    root.mkdir(exist_ok=True)
    sales = pd.DataFrame({'OrderID': ['001', '002', '003', '004'],
                          'OrderDate': ['2025-01-10', '2025-01-20', '2025-02-02', '2025-02-15'],
                          'CustomerID': ['010', '020', '010', '030'],
                          'Region': ['North', 'South', 'North', 'South'], 'Revenue': [100, 200, 150, 50]})
    with pd.ExcelWriter(root / 'sales.xlsx') as writer:
        pd.DataFrame({'Note': ['Select Orders for sales analysis']}).to_excel(writer, sheet_name='Readme', index=False)
        sales.to_excel(writer, sheet_name='Orders', index=False)
    pd.DataFrame({'ExpenseID': ['0001', '0002', '0003'], 'Department': ['IT', 'HR', 'IT'],
                  'Amount': [1200, 300, 800]}).to_csv(root / 'expenses.csv', index=False)
    pd.DataFrame({'TicketID': ['001', '002', '003'], 'Category': ['Billing', 'Login', 'Billing'],
                  'Status': ['Open', 'Closed', 'Open']}).to_csv(root / 'tickets.csv', index=False)
    months = pd.date_range('2023-01-01', periods=30, freq='MS')
    pd.DataFrame({'Date': months, 'Revenue': [1000 + i*25 + (i%3)*40 for i in range(30)]}).to_csv(root / 'monthly.csv', index=False)


if __name__ == '__main__':
    create()
