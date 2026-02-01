import requests
import json
import time

def test_simulation():
    wallet_id = 96261206 # A wallet known to exist from logs or previous tests
    
    print(f"\n🧪 TESTING SIMULATION FOR WALLET {wallet_id}")
    
    # 1. Test FREEZE action
    print("\n--- ACTION: FREEZE ---")
    payload = {
        "wallet_id": wallet_id,
        "action": "freeze",
        "target_wallets": []
    }
    
    try:
        response = requests.post("http://localhost:8000/api/pls/simulate", json=payload)
        if response.status_code == 200:
            data = response.json()
            print("✅ SUCCESS")
            print(f"Original Path: {data['original_paths'][0] if data['original_paths'] else 'None'}")
            print(f"Alternative Path: {data['alternative_paths'][0] if data['alternative_paths'] else 'None'}")
            
            risk = data.get('risk_redistribution', {}).get(str(wallet_id), {})
            if not risk: # Keys might be strings in JSON
                 risk = data.get('risk_redistribution', {}).get(wallet_id, {})
                 
            if risk:
                print(f"Risk Impact: {risk['before']} -> {risk['after']} ({risk['message']})")
            else:
                print("No risk redistribution data returned (possibly no change or no path)")
        else:
            print(f"❌ FAILED: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    # Wait a moment for server to be fully ready if it just started
    time.sleep(2) 
    test_simulation()
