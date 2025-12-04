"""
Lightweight LangGraph workflow: Researcher, Analyst, Reviewer.
Uses BM25-only retrieval (no heavy ML imports) and calls MCP servers for tools.
Logs all MCP tool calls to assets/screenshots/.
"""
import requests
import time
import json
from pathlib import Path
from rank_bm25 import BM25Okapi
import re

KNOWLEDGE_URL = "http://127.0.0.1:8001"
ACTION_URL = "http://127.0.0.1:8002"
LOG_DIR = Path(__file__).parent.parent / "assets" / "screenshots"
LOG_DIR.mkdir(parents=True, exist_ok=True)

DOCUMENTS = [
    "ACME CORP reported revenue of $1,200,000 in Q3 2024. Operating margin down 2%.",
    "ACME CORP internal policy: all financials are restricted and require approval.",
    "Company XYZ shows strong growth in SaaS with PRODUCT-A and PRODUCT-B.",
    "GLOBAL LTD maintains stable margins and steady manufacturing output.",
    "Policy: All employees must use MFA and approved devices. Confidential financials are restricted.",
    "Market note: Saudi technology sector shows increased investment appetite in Q3 2024.",
    "Analyst commentary: ACME CORP's margins hit by supply chain issues.",
    "Product brief: PRODUCT-A is targeted at mid-market customers and has ARR growth.",
    "Compliance: reporting deadlines are fiscal year end - 2024-12-31.",
    "Earnings note: GLOBAL LTD reported a 1.5% increase in productivity."
]

# BM25 retrieval (lightweight, no heavy ML imports)
tokenized = [re.findall(r"\w+", d.lower()) for d in DOCUMENTS]
bm25 = BM25Okapi(tokenized)

def bm25_search(query, top_k=5):
    tokens = re.findall(r"\w+", query.lower())
    scores = bm25.get_scores(tokens)
    top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:top_k]
    return [(i, scores[i], DOCUMENTS[i]) for i in top_idx]

def log_step(agent_name, step_name, content):
    """Log agent state to JSON file."""
    t = time.strftime('%Y%m%d_%H%M%S')
    filename = LOG_DIR / f"{agent_name}_{step_name}_{t}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(content, f, indent=2)
    print(f"Logged: {filename}")

def log_mcp_call(agent_name, tool_name, request, response, status):
    """Log an MCP tool call with request, response, and status."""
    t = time.strftime('%Y%m%d_%H%M%S')
    filename = LOG_DIR / f"{agent_name}_mcp_{tool_name}_{status}_{t}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump({
            'agent': agent_name,
            'tool': tool_name,
            'request': request,
            'response': response,
            'status': status
        }, f, indent=2)
    print(f"MCP call logged: {tool_name} -> {status}")

def researcher_agent(query):
    """Researcher: calls knowledge server and local BM25 retrieval."""
    # MCP call 1: search_documents on knowledge server
    try:
        resp = requests.post(
            f"{KNOWLEDGE_URL}/tools/search_documents",
            json={"query": query, "top_k": 5},
            timeout=5
        )
        search_results = resp.json()
        log_mcp_call('researcher', 'search_documents', 
                     {"query": query, "top_k": 5}, 
                     search_results, 'success')
    except Exception as e:
        print(f'Knowledge server search error: {e}')
        search_results = {'query': query, 'results': []}
        log_mcp_call('researcher', 'search_documents',
                     {"query": query, "top_k": 5},
                     str(e), 'error')
    
    # Local BM25 retrieval
    bm25_hits = bm25_search(query, top_k=5)
    
    # MCP call 2: extract_entities on knowledge server (if we have snippets)
    entities = []
    if search_results.get('results'):
        snippet = search_results['results'][0]['snippet']
        try:
            e = requests.post(
                f"{KNOWLEDGE_URL}/tools/extract_entities",
                json={"text": snippet},
                timeout=5
            )
            entities = e.json().get('entities', [])
            log_mcp_call('researcher', 'extract_entities',
                        {"text": snippet[:50]+"..."},
                        entities, 'success')
        except Exception as ex:
            log_mcp_call('researcher', 'extract_entities',
                        {"text": "snippet"}, str(ex), 'error')
    
    state = {
        'query': query,
        'search_results': search_results,
        'bm25_hits': bm25_hits,
        'entities': entities
    }
    log_step('researcher', 'evidence', state)
    
    return state

def analyst_agent(researcher_state):
    """Analyst: calls action server tools for risk computation."""
    companies = []
    
    # Extract company matches from BM25 hits
    for idx, score, text in researcher_state.get('bm25_hits', []):
        if 'ACME' in text.upper():
            companies.append({'name': 'ACME CORP', 'revenue': 1200000, 'sector': 'Technology'})
        if 'GLOBAL' in text.upper():
            companies.append({'name': 'GLOBAL LTD', 'revenue': 800000, 'sector': 'Manufacturing'})
    
    # MCP call 3: compute_risk on action server for each company
    for c in companies:
        try:
            resp = requests.post(
                f"{ACTION_URL}/tools/compute_risk",
                json={'data': c},
                timeout=5
            )
            c['risk'] = resp.json()
            log_mcp_call('analyst', 'compute_risk',
                        c, c['risk'], 'success')
        except Exception as e:
            c['risk'] = {'risk_score': None, 'error': str(e)}
            log_mcp_call('analyst', 'compute_risk',
                        c, str(e), 'error')
    
    analysis = {'companies': companies}
    log_step('analyst', 'analysis', analysis)
    
    return {
        'summary': f'Analyst computed risk scores for {len(companies)} companies',
        'companies': companies
    }

def reviewer_agent(summary_state):
    """Reviewer: generates structured report via action server."""
    companies = summary_state.get('companies', [])
    report_payload = {
        'title': 'Automated Analyst Report',
        'summary': summary_state.get('summary', ''),
        'recommendations': [f"Review {c['name']} (risk: {c.get('risk',{}).get('risk_score', 'N/A')})" for c in companies]
    }
    
    # MCP call 4: generate_structured_report on action server
    try:
        r = requests.post(
            f"{ACTION_URL}/tools/generate_structured_report",
            json={'data': report_payload},
            timeout=5
        )
        report = r.json()
        log_mcp_call('reviewer', 'generate_structured_report',
                    report_payload, report, 'success')
    except Exception as e:
        report = {'report_markdown': f"Report generation error: {e}"}
        log_mcp_call('reviewer', 'generate_structured_report',
                    report_payload, str(e), 'error')
    
    log_step('reviewer', 'final_report', report)
    return report

if __name__ == '__main__':
    query = "ACME revenue Q3"
    print(f"\n=== LangGraph Multi-Agent Workflow ===")
    print(f"Query: {query}\n")
    
    print(">>> Researcher Agent")
    researcher_state = researcher_agent(query)
    print(f"    Found {len(researcher_state['bm25_hits'])} BM25 hits\n")
    
    print(">>> Analyst Agent")
    analyst_state = analyst_agent(researcher_state)
    print(f"    Analyzed {len(analyst_state.get('companies', []))} companies\n")
    
    print(">>> Reviewer Agent")
    reviewer_state = reviewer_agent(analyst_state)
    print(f"\n{reviewer_state.get('report_markdown','N/A')[:300]}\n")
    
    print("=== Workflow Complete ===")
    print(f"Agent logs saved to: assets/screenshots/")
    print(f"Check the JSON files for MCP tool calls and responses.")
