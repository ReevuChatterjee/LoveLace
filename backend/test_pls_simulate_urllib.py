import urllib.request
import json
import time

def test_simulation():
    wallet_id = 96261206
    url = "http://localhost:8000/api/pls/simulate"
    
    payload = {
        "wallet_id": wallet_id,
        "action": "freeze",
        "target_wallets": []
    }
    
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    
    print(f"Testing Simulation for Wallet {wallet_id}...")
    
    try:
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                body = response.read().decode('utf-8')
                res_json = json.loads(body)
                print("✅ SUCCESS")
                print(json.dumps(res_json, indent=2))
            else:
                print(f"❌ FAILED: {response.status}")
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    test_simulation()
