import pandas as pd
import numpy as np
import os

def generate_hackathon_data():
    # Create files directory if it doesn't exist
    os.makedirs("files", exist_ok=True)
    
    months = pd.date_range(start="2025-03-01", periods=12, freq='MS').strftime('%Y-%m-%d').tolist()
    lobs = ["Consumer Banking", "Investment Banking", "Credit Card Services"]
    
    # 1. Generate AWS Cost CSVs for each LoB
    for lob in lobs:
        if lob == "Investment Banking":
            # Simulate a spike in month 4
            costs = [5000, 5200, 5100, 9500, 9800, 10000, 10200, 10500, 10800, 11000, 11200, 11500]
        elif lob == "Credit Card Services":
            # Simulate efficient, slow growth
            costs = [3000, 3100, 3250, 3300, 3450, 3500, 3600, 3700, 3800, 3900, 4000, 4100]
        else: # Consumer
            costs = [7000, 7200, 7500, 7700, 8000, 8200, 8400, 8600, 8800, 9000, 9200, 9400]
            
        df_aws = pd.DataFrame({"Month": months, "LoB": [lob]*12, "AWS_Spend": costs})
        df_aws.to_csv(f"files/{lob.replace(' ', '_').lower()}_aws.csv", index=False)

    # 2. Generate Company Sales CSV (Revenue and Transactions)
    sales_data = []
    for month in months:
        # Consumer: Steady Revenue
        sales_data.append([month, "Consumer Banking", 150000, 50000])
        # Investment: Revenue NOT keeping up with cost spike
        sales_data.append([month, "Investment Banking", 200000, 5000])
        # Credit Card: Revenue growing FASTER than costs
        sales_data.append([month, "Credit Card Services", 80000 + (months.index(month)*15000), 20000])

    df_sales = pd.DataFrame(sales_data, columns=["Month", "LoB", "Revenue", "Transactions"])
    df_sales.to_csv("files/company_sales_data.csv", index=False)
    print("✅ All 4 CSV files generated in the 'files' directory!")

generate_hackathon_data()