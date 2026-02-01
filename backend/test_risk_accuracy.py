import sys
import time
import json
try:
    from urllib.request import urlopen
    from urllib.error import URLError
except ImportError:
    print("Using legacy urllib")

# Wait for server to be ready
for i in range(10):
    try:
        response = urlopen('http://localhost:8000/api/transactions?page=1&page_size=2')
        data = json.loads(response.read().decode())
        
        print("=" * 60)
        print("API Response Test - risk_accuracy field")
        print("=" * 60)
        
        if data.get('transactions'):
            for tx in data['transactions']:
                print(f"\nTransaction ID: {tx.get('tx_id')}")
                print(f"  risk_score: {tx.get('risk_score')}")
                print(f"  risk_accuracy: {tx.get('risk_accuracy')}")
                print(f"  fan_out_count: {tx.get('fan_out_count')}")
                print(f"  peeling_score: (not in response)")
        else:
            print("No transactions found")
        
        sys.exit(0)
    except (URLError, Exception) as e:
        print(f"Attempt {i+1}: Server not ready yet, waiting...")
        time.sleep(2)

print("Server did not start in time")
sys.exit(1)
