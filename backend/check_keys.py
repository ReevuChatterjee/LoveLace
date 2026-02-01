import sys
import os
from pathlib import Path

# Add backend to path
sys.path.append(os.getcwd())

from services.data_loader import data_loader

print("Loading data...")
try:
    data_loader.load_all()

    print(f"Total wallets: {len(data_loader.wallet_features)}")
    if len(data_loader.wallet_features) > 0:
        first_key = next(iter(data_loader.wallet_features))
        print(f"First key: {first_key} (Type: {type(first_key)})")
        
        # Check specific key from user request if possible? No, finding random.
        
        # Try to look up using int
        try:
            test_id_int = int(first_key)
            if test_id_int in data_loader.wallet_features:
                print(f"Lookup {test_id_int} (int) SUCCEEDED.")
            else:
                print(f"Lookup {test_id_int} (int) FAILED.")
                
            test_id_str = str(first_key)
            if test_id_str in data_loader.wallet_features:
                print(f"Lookup '{test_id_str}' (str) SUCCEEDED.")
            else:
                print(f"Lookup '{test_id_str}' (str) FAILED.")
                
        except Exception as e:
            print(f"Error converting key: {e}")
except Exception as e:
    print(f"Failed to load: {e}")
