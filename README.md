# Intelligent Research & Decision Assistant (Course Project)

This repository contains a complete starter implementation for the final assignment:
- Advanced RAG notebook (`rag_notebook/advanced_rag.ipynb`)
- Two MCP servers (knowledge + action)
- LangGraph multi-agent workflow example (`langgraph_workflow/workflow.py`)
- Scripts to run servers and example runs
- Report skeleton in `report/final_report.md`

See `requirements.txt` for Python dependencies and `scripts/run_servers.ps1` to start both MCP servers locally.

Notes:
- The code is scaffolded and provides working, minimal implementations of the servers and workflow. You should fill in model keys and expand RAG data for your chosen use case.
- Use Option A/B/C/D (choose one) and update the dataset files under the knowledge server resources.

Quick start (PowerShell):

```powershell
cd [project directory]
pip install -r requirements.txt
# In two terminals run:
# Terminal 1
python mcp_servers\knowledge_server\main.py
# Terminal 2
python mcp_servers\action_server\main.py
# Then run the LangGraph workflow (after installing dependencies)
python langgraph_workflow\workflow.py
```
