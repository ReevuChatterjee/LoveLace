import sys
import time
import json
try:
    from urllib.request import urlopen
    from urllib.error import URLError
except ImportError:
    print("Using legacy urllib")

# Wait for server to be ready and test PLS endpoints
# Increased wait time to 60 seconds (30 attempts * 2s)
print("Waiting for server to start...")
for i in range(30):
    try:
        # Test PLS prediction endpoint
        response = urlopen('http://localhost:8000/api/pls/predict/230425980')
        data = json.loads(response.read().decode())
        
        print("=" * 60)
        print("PLS API Test - Prediction Endpoint")
        print("=" * 60)
        
        print("\n🔮 NEXT-HOP PREDICTIONS:")
        print(f"  1-hop: {len(data['predictions']['1_hop'])} predictions")
        if data['predictions']['1_hop']:
            top = data['predictions']['1_hop'][0]
            print(f"    Top: Wallet {top['wallet_id']} ({top['probability']*100:.1f}%)")
        
        print(f"\n📊 STRATEGY:")
        print(f"  Predicted: {data['strategy']['predicted']}")
        print(f"  Confidence: {data['strategy']['confidence']*100:.1f}%")
        
        print(f"\n⏱️  TIME-TO-EVENT:")
        print(f"  Window: {data['time_to_next']['window']}")
        print(f"  Confidence: {data['time_to_next']['confidence']*100:.0f}%")
        
        print(f"\n✅ PLS API is working correctly!")
        sys.exit(0)
    except (URLError, Exception) as e:
        status = "Connection refused"
        if hasattr(e, 'code'):
            status = f"HTTP {e.code}"
        elif hasattr(e, 'reason'):
            status = f"Reason: {e.reason}"
            
        print(f"Attempt {i+1}/30: Server not ready yet ({status})...")
        time.sleep(2)

print("❌ Server did not start in time")
sys.exit(1)
