from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
import csv
import json
import os
from fastapi.responses import FileResponse

app = FastAPI(title="MCP Knowledge Server")

RES_DIR = os.path.join(os.path.dirname(__file__), "resources")

# Simple in-memory load of dataset.csv for sample facts
DATASET_CSV = os.path.join(RES_DIR, "dataset.csv")
POLICIES_JSON = os.path.join(RES_DIR, "policies.json")
REPORTS_MD = os.path.join(RES_DIR, "reports.md")

companies_index = {}

def load_dataset():
    global companies_index
    companies_index = {}
    if not os.path.exists(DATASET_CSV):
        return
    with open(DATASET_CSV, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            name = row.get('name')
            if name:
                companies_index[name.lower()] = row

load_dataset()

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5

@app.get("/resources/policies.json")
def get_policies():
    if os.path.exists(POLICIES_JSON):
        return FileResponse(POLICIES_JSON, media_type='application/json')
    raise HTTPException(status_code=404, detail="policies.json not found")

@app.get("/resources/reports.md")
def get_reports_md():
    if os.path.exists(REPORTS_MD):
        return FileResponse(REPORTS_MD, media_type='text/markdown')
    raise HTTPException(status_code=404, detail="reports.md not found")

@app.post("/tools/search_documents")
def search_documents(req: SearchRequest):
    # Minimal implementation: search over reports.md and policies.json text
    results = []
    query = req.query.lower()
    files = [POLICIES_JSON, REPORTS_MD]
    for path in files:
        if not os.path.exists(path):
            continue
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        if query in text.lower():
            # simple snippet
            idx = text.lower().find(query)
            start = max(0, idx-120)
            end = min(len(text), idx+120)
            snippet = text[start:end]
            results.append({"source": os.path.basename(path), "snippet": snippet})
    return {"query": req.query, "results": results[:req.top_k]}

class ExtractRequest(BaseModel):
    text: str

@app.post("/tools/extract_entities")
def extract_entities(req: ExtractRequest):
    # Very small placeholder entity extractor (names, dates, COMPANY-like uppercase words)
    text = req.text
    entities = []
    import re
    # dates pattern (very naive)
    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text)
    for d in dates:
        entities.append({"text": d, "type": "DATE"})
    # uppercase words (potential ORG)
    orgs = re.findall(r"\b[A-Z][A-Z]{2,}\b", text)
    for o in set(orgs):
        entities.append({"text": o, "type": "ORG"})
    # dollar amounts
    amounts = re.findall(r"\$\s?\d+[\,\d]*", text)
    for a in amounts:
        entities.append({"text": a, "type": "MONEY"})
    return {"entities": entities}

class CompanyRequest(BaseModel):
    name: str

@app.post("/tools/get_company_facts")
def get_company_facts(req: CompanyRequest):
    name = req.name.lower()
    row = companies_index.get(name)
    if not row:
        raise HTTPException(status_code=404, detail=f"Company {req.name} not found")
    return {"company": req.name, "facts": row}

@app.get("/prompt_template")
def prompt_template():
    # Example prompt template JSON
    template = {
        "name": "summary_prompt",
        "template": "Given the following passages: {passages}\n\nProvide a concise summary, highlight risks, and suggest next actions."
    }
    return template

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)
