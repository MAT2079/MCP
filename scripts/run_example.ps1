# Convenience script: start MCP servers (manual) and run the workflow
Write-Host "1) In two separate PowerShell windows run:" -ForegroundColor Cyan
Write-Host "   python .\mcp_servers\knowledge_server\main.py" -ForegroundColor Yellow
Write-Host "   python .\mcp_servers\action_server\main.py" -ForegroundColor Yellow
Write-Host "2) After servers are up, run the workflow script:" -ForegroundColor Cyan
Write-Host "   python .\langgraph_workflow\workflow.py" -ForegroundColor Yellow
Write-Host "3) Optionally generate the workflow diagram:" -ForegroundColor Cyan
Write-Host "   python .\langgraph_workflow\generate_diagram.py" -ForegroundColor Yellow
