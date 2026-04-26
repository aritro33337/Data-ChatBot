import os
import urllib.request
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

url = 'https://amqpieazlhgjiauybhac.supabase.co/rest/v1/orders?select=*'
req = urllib.request.Request(url)
req.add_header('apikey', os.getenv('SUPABASE_KEY'))
data = json.loads(urllib.request.urlopen(req).read())

total = len(data)
delivered = len([d for d in data if d['order_status'] == 'delivered'])

# Average delivery time
delivery_times = []
for d in data:
    if d['order_status'] == 'delivered' and d['order_delivered_customer_date'] and d['order_purchase_timestamp']:
        end = datetime.fromisoformat(d['order_delivered_customer_date'].replace('Z', '+00:00'))
        start = datetime.fromisoformat(d['order_purchase_timestamp'].replace('Z', '+00:00'))
        delivery_times.append((end - start).total_seconds() / 86400)

avg_time = sum(delivery_times) / len(delivery_times) if delivery_times else 0

total_2021 = len([d for d in data if d['order_purchase_timestamp'] and d['order_purchase_timestamp'].startswith('2021')])

print(f"Total: {total}, Delivered: {delivered}, Avg_Time: {avg_time}, 2021: {total_2021}")
