"""Generate a simple workflow diagram (Researcher -> Analyst -> Reviewer).
Saves `workflow_diagram.png` in the workflow folder.
"""
import networkx as nx
import matplotlib.pyplot as plt
from pathlib import Path

OUT = Path(__file__).parent / 'workflow_diagram.png'

def generate():
    G = nx.DiGraph()
    G.add_node('Researcher')
    G.add_node('Analyst')
    G.add_node('Reviewer')
    G.add_edge('Researcher', 'Analyst')
    G.add_edge('Analyst', 'Reviewer')
    G.add_edge('Reviewer', 'Analyst')
    pos = {'Researcher': (0,0), 'Analyst': (1,0), 'Reviewer': (2,0)}
    plt.figure(figsize=(6,2))
    nx.draw(G, pos, with_labels=True, node_size=2500, node_color='#a6cee3')
    plt.title('LangGraph Multi-Agent Workflow')
    plt.tight_layout()
    plt.savefig(OUT)
    print('Saved diagram to', OUT)

if __name__ == '__main__':
    generate()
