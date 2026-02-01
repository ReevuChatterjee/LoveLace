import torch
import pickle
from pathlib import Path

models_path = Path("d:/antigravity_hack/models")

try:
    print("--- Inspecting probs_all.pt ---")
    probs = torch.load(models_path / "probs_all.pt", map_location=torch.device('cpu'), weights_only=False)
    print(f"Type: {type(probs)}")
    if isinstance(probs, torch.Tensor):
        print(f"Shape: {probs.shape}")
        print(f"Sample: {probs[:5]}")
    elif isinstance(probs, dict):
        print(f"Keys: {list(probs.keys())[:5]}")
    
    print("\n--- Inspecting node_mapping_all.pkl ---")
    with open(models_path / "node_mapping_all.pkl", "rb") as f:
        mapping = pickle.load(f)
        print(f"Type: {type(mapping)}")
        print(f"Size: {len(mapping)}")
        print(f"Sample items: {list(mapping.items())[:5]}")
        
except Exception as e:
    print(f"Error: {e}")
