import pickle
import torch
import pandas as pd
import networkx as nx
from pathlib import Path

models_path = Path('models')

# Load node mapping
print('--- Node Mapping ---')
with open(models_path / 'node_mapping_all.pkl', 'rb') as f:
    node_mapping = pickle.load(f)
print(f'Type: {type(node_mapping)}')
print(f'Length: {len(node_mapping)}')
first_key = next(iter(node_mapping.keys()))
first_val = node_mapping[first_key]
print(f'First key type: {type(first_key)}, value: {first_key}')
print(f'First val type: {type(first_val)}, value: {first_val}')

# Reverse mapping
reverse_mapping = {v: k for k, v in node_mapping.items()}
print(f'Reverse mapping length: {len(reverse_mapping)}')

# Build test graph
print('\n--- Building Test Graph ---')
graph = nx.DiGraph()
for node_idx in range(len(node_mapping)):
    wallet_id = reverse_mapping.get(node_idx, node_idx)
    graph.add_node(wallet_id)
print(f'Graph nodes: {graph.number_of_nodes()}')

# Load edgelist
print('\n--- Edgelist ---')
edge_path = models_path / 'elliptic_txs_edgelist.csv'
edges_df = pd.read_csv(edge_path)
print(f'Columns: {edges_df.columns.tolist()}')
print(f'Total edges in CSV: {len(edges_df)}')
print(f'txId1 type: {edges_df["txId1"].dtype}')
print(f'txId2 type: {edges_df["txId2"].dtype}')
print(f'First 5 txId1: {edges_df["txId1"].iloc[:5].tolist()}')
print(f'First 5 txId2: {edges_df["txId2"].iloc[:5].tolist()}')

# Test edge adding logic
print('\n--- Testing Edge Logic ---')
valid_nodes = set(graph.nodes())
print(f'Valid nodes type: {type(next(iter(valid_nodes)))}')
print(f'First 5 valid nodes: {list(valid_nodes)[:5]}')

edge_count = 0
failed_count = 0
for idx, row in enumerate(edges_df.itertuples()):
    u, v = row.txId1, row.txId2
    if u in valid_nodes and v in valid_nodes:
        graph.add_edge(u, v, amount=1000.0)
        edge_count += 1
    else:
        failed_count += 1
    
    if idx < 10:
        print(f'Row {idx}: u={u} (type={type(u)}), v={v} (type={type(v)}), u_in_graph={u in valid_nodes}, v_in_graph={v in valid_nodes}')

print(f'\nSuccessfully added edges: {edge_count}')
print(f'Failed edges: {failed_count}')
print(f'Final graph edges: {graph.number_of_edges()}')
