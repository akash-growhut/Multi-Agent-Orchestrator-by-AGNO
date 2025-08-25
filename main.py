"""
Main FastAPI application for Multi-Agent Orchestrator
"""
import os
import uvicorn
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, Dict, Any
from dotenv import load_dotenv
import json

from orchestrator import orchestrator
from tools.google_tools import google_tools

# Load environment variables
load_dotenv()

app = FastAPI(title="Multi-Agent Orchestrator", description="Orchestrate tasks across GitHub, Gmail, and Google Calendar")

# Setup templates and static files
templates = Jinja2Templates(directory="templates")

# Create templates directory if it doesn't exist
os.makedirs("templates", exist_ok=True)
os.makedirs("static", exist_ok=True)

try:
    app.mount("/static", StaticFiles(directory="static"), name="static")
except Exception:
    pass  # Directory might not exist yet


class WorkflowRequest(BaseModel):
    task: str
    repository: Optional[str] = None
    pr_number: Optional[int] = None
    attendees: Optional[str] = None


class WorkflowResponse(BaseModel):
    status: str
    message: str
    results: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page with task input form"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/status")
async def status():
    """API status endpoint"""
    return {
        "status": "online",
        "agents": {
            "github": "ready",
            "calendar": "ready",
            "gmail": "ready",
            "orchestrator": "ready"
        },
        "integrations": {
            "github_token": bool(os.getenv("GITHUB_TOKEN")),
            "google_oauth": bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))
        }
    }


@app.post("/execute", response_model=WorkflowResponse)
async def execute_workflow(workflow_request: WorkflowRequest):
    """Execute a workflow based on user input"""
    try:
        # Execute the workflow
        result = orchestrator.execute_workflow(workflow_request.task)
        
        return WorkflowResponse(
            status=result.get("status", "unknown"),
            message=result.get("message", "Workflow executed"),
            results=result.get("results"),
            error=result.get("error")
        )
    
    except Exception as e:
        return WorkflowResponse(
            status="error",
            message="Failed to execute workflow",
            error=str(e)
        )


@app.post("/execute-form")
async def execute_workflow_form(
    request: Request,
    task: str = Form(...),
    repository: Optional[str] = Form(None),
    pr_number: Optional[int] = Form(None),
    attendees: Optional[str] = Form(None)
):
    """Execute workflow from HTML form"""
    try:
        # Build task string with additional parameters
        full_task = task
        if repository and pr_number:
            full_task += f" in repository {repository} PR #{pr_number}"
        if attendees:
            full_task += f" with attendees {attendees}"
        
        result = orchestrator.execute_workflow(full_task)
        
        return templates.TemplateResponse("result.html", {
            "request": request,
            "task": task,
            "result": result,
            "result_json": json.dumps(result, indent=2)
        })
    
    except Exception as e:
        return templates.TemplateResponse("result.html", {
            "request": request,
            "task": task,
            "result": {"status": "error", "error": str(e)},
            "result_json": json.dumps({"status": "error", "error": str(e)}, indent=2)
        })


@app.get("/auth/google")
async def google_auth():
    """Initiate Google OAuth flow"""
    try:
        auth_result = google_tools.authenticate()
        if auth_result.get("auth_required"):
            return RedirectResponse(url=auth_result["auth_url"])
        else:
            return {"status": "already_authenticated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/auth/google/callback")
async def google_auth_callback(code: str):
    """Handle Google OAuth callback"""
    try:
        # This would normally handle the OAuth callback
        # For now, return a simple success message
        return HTMLResponse("""
        <html>
            <body>
                <h2>Authentication Successful!</h2>
                <p>You can now close this window and return to the application.</p>
                <script>window.close();</script>
            </body>
        </html>
        """)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/examples")
async def get_examples():
    """Get example workflows"""
    examples = [
        {
            "title": "PR Review Workflow",
            "description": "Check a GitHub PR and schedule a meeting if issues are found",
            "task": "Check PR #123 in myorg/myrepo and schedule a meeting with john if there are issues",
            "parameters": {
                "repository": "myorg/myrepo",
                "pr_number": 123,
                "attendees": "john, sarah"
            }
        },
        {
            "title": "Email Meeting Workflow",
            "description": "Check emails for meeting requests and create calendar events",
            "task": "Check my emails for meeting requests and create calendar events",
            "parameters": {}
        },
        {
            "title": "Repository Health Check",
            "description": "Get overall health status of a GitHub repository",
            "task": "Check the health of myorg/myrepo repository",
            "parameters": {
                "repository": "myorg/myrepo"
            }
        },
        {
            "title": "Calendar Overview",
            "description": "Get upcoming calendar events",
            "task": "Show my upcoming calendar events for the next week",
            "parameters": {}
        },
        {
            "title": "Recent Emails",
            "description": "Get recent Gmail messages",
            "task": "Show my recent emails",
            "parameters": {}
        }
    ]
    
    return {"examples": examples}


if __name__ == "__main__":
    # Run the server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )



