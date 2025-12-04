from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import yaml
import os
from fastapi.responses import FileResponse

app = FastAPI(title="MCP Action Server")
RES_DIR = os.path.join(os.path.dirname(__file__), "resources")
CONFIG_YAML = os.path.join(RES_DIR, "config.yaml")

class ComputeRiskRequest(BaseModel):
    data: dict

class CompareOptionsRequest(BaseModel):
    opt1: dict
    opt2: dict

class ReportRequest(BaseModel):
    data: dict

@app.get("/resources/config.yaml")
def get_config():
    if os.path.exists(CONFIG_YAML):
        return FileResponse(CONFIG_YAML, media_type='application/x-yaml')
    raise HTTPException(status_code=404, detail="config.yaml not found")

@app.post("/tools/compute_risk")
def compute_risk(req: ComputeRiskRequest):
    # Very simple risk scoring: higher revenue -> lower risk; presence of 'flag' increases risk
    d = req.data
    revenue = float(d.get('revenue', 0))
    base = 50.0
    if revenue > 1000000:
        base -= 20
    if d.get('notes') and 'risk' in d.get('notes').lower():
        base += 30
    # scale to 0-100
    score = max(0, min(100, base))
    return {"risk_score": score, "explanation": "Simple heuristic: higher revenue reduces baseline risk."}

@app.post("/tools/compare_options")
def compare_options(req: CompareOptionsRequest):
    # Compare two option dicts by simple weighted utility: revenue * 0.6 + (1/risk)*40
    def utility(opt):
        rev = float(opt.get('revenue', 0))
        risk = float(opt.get('risk', 50))
        return rev * 0.0001 * 0.6 + (1.0/(1+risk)) * 40
    u1 = utility(req.opt1)
    u2 = utility(req.opt2)
    preferred = "opt1" if u1 >= u2 else "opt2"
    return {"utility": {"opt1": u1, "opt2": u2}, "preferred": preferred}

@app.post("/tools/generate_structured_report")
def generate_structured_report(req: ReportRequest):
    d = req.data
    title = d.get('title', 'Automated Report')
    summary = d.get('summary', '')
    recommendations = d.get('recommendations', [])
    md = f"# {title}\n\n## Summary\n\n{summary}\n\n## Recommendations\n\n"
    for r in recommendations:
        md += f"- {r}\n"
    return {"report_markdown": md}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002)
