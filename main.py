import requests
import pandas as pd
import io
import os
from datetime import datetime

# Real-world threshold ($300/MWh)
PRICE_THRESHOLD = 300.0  

# Securely load the webhook from the system environment
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")

def fetch_aemo_data():
    current_ym = datetime.now().strftime("%Y%m")
    url = f"https://aemo.com.au/aemo/data/nem/priceanddemand/PRICE_AND_DEMAND_{current_ym}_QLD1.csv"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        csv_data = io.StringIO(response.text)
        df = pd.read_csv(csv_data)
        return df
    else:
        print(f"Failed to fetch data. HTTP Status Code: {response.status_code}")
        return None

def check_price_anomaly(df, threshold):
    latest_record = df.iloc[-1]
    timestamp = str(latest_record['SETTLEMENTDATE']).strip()
    demand = float(latest_record['TOTALDEMAND'])
    price = float(latest_record['RRP'])
    
    is_spike = price > threshold
    summary = f"[{timestamp}] QLD Grid Status: Price = ${price:.2f}/MWh | Demand = {demand:.1f} MW"
    data_payload = {"timestamp": timestamp, "price": price, "demand": demand}
    
    return is_spike, summary, data_payload

def send_discord_alert(message):
    if not DISCORD_WEBHOOK_URL:
        print("Error: DISCORD_WEBHOOK_URL environment variable is not set.")
        return

    payload = {
        "content": f"🚨 **AEMO PRICE SPIKE ALERT** 🚨\n{message}"
    }
    
    print("Sending alert to Discord...")
    response = requests.post(DISCORD_WEBHOOK_URL, json=payload)
    
    if response.status_code == 204:
        print("Successfully sent message to Discord!")
    else:
        print(f"Failed to send message. HTTP Status Code: {response.status_code}")

if __name__ == "__main__":
    print("Fetching live AEMO data...")
    aemo_df = fetch_aemo_data()
    
    if aemo_df is not None:
        is_spike, summary, payload = check_price_anomaly(aemo_df, PRICE_THRESHOLD)
        
        print("\n--- TRANSFORMATION RESULTS ---")
        print(summary)
        
        if is_spike:
            print(f"ALERT TRIGGERED! Current price ${payload['price']:.2f} exceeds threshold.")
            send_discord_alert(summary)
        else:
            print(f"Price is normal (Below threshold of ${PRICE_THRESHOLD:.2f}/MWh). No alert sent.")