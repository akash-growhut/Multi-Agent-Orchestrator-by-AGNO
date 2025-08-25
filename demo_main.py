"""
Demo version of Multi-Agent Orchestrator that works without Agno dependencies
This demonstrates the UI and basic workflow structure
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
import re
from datetime import datetime

# Load environment variables
load_dotenv()

app = FastAPI(title="Multi-Agent Orchestrator Demo", description="Demo of multi-agent orchestration system")

# Setup templates
templates = Jinja2Templates(directory="templates")

try:
    app.mount("/static", StaticFiles(directory="static"), name="static")
except Exception:
    pass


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


class DemoOrchestrator:
    """Demo orchestrator that simulates agent behavior without external dependencies"""
    
    def parse_intent(self, user_input: str) -> Dict[str, Any]:
        """Parse user intent and extract key information"""
        intent = {
            "original_request": user_input,
            "platforms": [],
            "actions": [],
            "entities": {},
            "workflow_type": "simple"
        }
        
        # Detect platforms
        if any(word in user_input.lower() for word in ["github", "pr", "pull request", "repository", "repo"]):
            intent["platforms"].append("github")
        
        if any(word in user_input.lower() for word in ["calendar", "meeting", "schedule", "meet"]):
            intent["platforms"].append("calendar")
        
        if any(word in user_input.lower() for word in ["email", "gmail", "send", "notify"]):
            intent["platforms"].append("gmail")
        
        # Extract PR numbers
        pr_matches = re.findall(r'#(\d+)|pr\s*(\d+)', user_input.lower())
        if pr_matches:
            intent["entities"]["pr_number"] = int([match for match in pr_matches[0] if match][0])
        
        # Extract repository names
        repo_matches = re.findall(r'(\w+/\w+)|repository\s+(\w+)', user_input.lower())
        if repo_matches:
            intent["entities"]["repository"] = [match for match in repo_matches[0] if match][0]
        
        # Extract attendees
        name_patterns = [
            r'with\s+(\w+)',
            r'invite\s+(\w+)',
            r'attendees?\s*:?\s*([a-zA-Z\s,]+)'
        ]
        
        attendees = []
        for pattern in name_patterns:
            matches = re.findall(pattern, user_input, re.IGNORECASE)
            for match in matches:
                if isinstance(match, str):
                    attendees.extend([name.strip() for name in match.split(',') if name.strip()])
        
        if attendees:
            intent["entities"]["attendees"] = list(set(attendees))
        
        # Determine workflow type
        if len(intent["platforms"]) > 1:
            intent["workflow_type"] = "multi_platform"
        
        return intent
    
    def execute_pr_review_workflow_demo(self, repo_name: str, pr_number: int, attendees: list) -> Dict[str, Any]:
        """Demo PR review workflow"""
        workflow_results = {
            "status": "completed",
            "steps": [
                "Analyzing PR status",
                "Checking for issues",
                "Scheduling review meeting",
                "Sending notifications"
            ],
            "results": {
                "pr_analysis": {
                    "pr_number": pr_number,
                    "repo": repo_name,
                    "title": f"Feature: Add new authentication method",
                    "author": "developer123",
                    "has_issues": True,
                    "issues_found": [
                        "Merge conflicts detected",
                        "CI/CD checks failing: test-suite",
                        "High number of comments (15)"
                    ]
                },
                "meeting": {
                    "status": "success",
                    "event_id": "demo_event_123",
                    "event_url": "https://calendar.google.com/event/demo_123",
                    "meet_link": "https://meet.google.com/demo-meeting-link",
                    "message": "Meeting scheduled successfully"
                },
                "notifications": {
                    "status": "success",
                    "emails_sent": len(attendees),
                    "total_recipients": len(attendees),
                    "message": f"Notifications sent to {len(attendees)} attendees"
                }
            },
            "message": f"PR #{pr_number} has issues. Meeting scheduled and team notified."
        }
        return workflow_results
    
    def execute_email_meeting_workflow_demo(self) -> Dict[str, Any]:
        """Demo email meeting workflow"""
        return {
            "status": "completed",
            "steps": [
                "Checking emails for meeting requests",
                "Analyzing email content",
                "Finding available time slots",
                "Creating calendar events"
            ],
            "results": {
                "meeting_requests": {
                    "status": "success",
                    "meeting_requests": [
                        {
                            "email_id": "demo_email_1",
                            "subject": "Let's discuss the new feature",
                            "sender": "product@company.com",
                            "snippet": "Can we schedule a meeting to discuss the authentication feature?"
                        },
                        {
                            "email_id": "demo_email_2", 
                            "subject": "Code review session",
                            "sender": "tech-lead@company.com",
                            "snippet": "I'd like to schedule a code review session for next week"
                        }
                    ],
                    "count": 2
                },
                "scheduled_meetings": [
                    {
                        "email_subject": "Let's discuss the new feature",
                        "meeting": {
                            "status": "success",
                            "event_id": "demo_event_456",
                            "meet_link": "https://meet.google.com/demo-meeting-2"
                        }
                    }
                ]
            },
            "message": "Found 2 meeting requests, scheduled 1 meeting successfully"
        }
    
    def execute_workflow(self, user_input: str) -> Dict[str, Any]:
        """Demo workflow execution"""
        intent = self.parse_intent(user_input)
        
        # Route to appropriate demo workflow
        if intent["workflow_type"] == "multi_platform":
            if "github" in intent["platforms"] and "calendar" in intent["platforms"]:
                repo = intent["entities"].get("repository", "myorg/myrepo")
                pr_num = intent["entities"].get("pr_number", 123)
                attendees = intent["entities"].get("attendees", ["john", "sarah"])
                
                return self.execute_pr_review_workflow_demo(repo, pr_num, attendees)
            
            elif "gmail" in intent["platforms"] and "calendar" in intent["platforms"]:
                return self.execute_email_meeting_workflow_demo()
        
        # Single platform demo workflows
        elif "github" in intent["platforms"]:
            repo = intent["entities"].get("repository", "myorg/myrepo")
            if intent["entities"].get("pr_number"):
                return {
                    "status": "completed",
                    "results": {
                        "pr_analysis": {
                            "pr_number": intent["entities"]["pr_number"],
                            "repo": repo,
                            "title": "Feature: Add user authentication",
                            "state": "open",
                            "author": "developer123",
                            "has_issues": False,
                            "issues_found": []
                        }
                    },
                    "message": f"PR #{intent['entities']['pr_number']} analyzed - no issues found"
                }
            else:
                return {
                    "status": "completed",
                    "results": {
                        "repo_health": {
                            "repo": repo,
                            "open_prs": 8,
                            "open_issues": 12,
                            "alerts": []
                        }
                    },
                    "message": f"Repository {repo} health check completed"
                }
        
        elif "calendar" in intent["platforms"]:
            return {
                "status": "completed",
                "results": {
                    "calendar_events": {
                        "status": "success",
                        "events": [
                            {
                                "id": "demo_event_1",
                                "summary": "Daily Standup",
                                "start_time": "2024-01-15T09:00:00Z",
                                "attendees": ["team@company.com"]
                            },
                            {
                                "id": "demo_event_2",
                                "summary": "PR Review Session",
                                "start_time": "2024-01-15T14:00:00Z",
                                "attendees": ["john@company.com", "sarah@company.com"]
                            }
                        ],
                        "count": 2
                    }
                },
                "message": "Retrieved 2 upcoming calendar events"
            }
        
        elif "gmail" in intent["platforms"]:
            return {
                "status": "completed",
                "results": {
                    "recent_emails": {
                        "status": "success",
                        "emails": [
                            {
                                "id": "demo_email_1",
                                "subject": "Weekly Team Update",
                                "sender": "manager@company.com",
                                "date": "2024-01-15T08:30:00Z",
                                "snippet": "Here's this week's team update..."
                            },
                            {
                                "id": "demo_email_2",
                                "subject": "Code Review Needed",
                                "sender": "developer@company.com", 
                                "date": "2024-01-15T07:45:00Z",
                                "snippet": "Please review my latest PR..."
                            }
                        ],
                        "count": 2
                    }
                },
                "message": "Retrieved 2 recent emails"
            }
        
        return {
            "status": "error",
            "error": "Could not understand the request. Please specify GitHub, Calendar, or Gmail operations.",
            "intent_parsed": intent
        }


# Initialize demo orchestrator
demo_orchestrator = DemoOrchestrator()


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page with task input form"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/status")
async def status():
    """API status endpoint"""
    return {
        "status": "online (demo mode)",
        "agents": {
            "github": "demo",
            "calendar": "demo", 
            "gmail": "demo",
            "orchestrator": "demo"
        },
        "integrations": {
            "github_token": False,
            "google_oauth": False
        },
        "note": "This is a demo version. Real integrations require API credentials."
    }


@app.post("/execute", response_model=WorkflowResponse)
async def execute_workflow(workflow_request: WorkflowRequest):
    """Execute a demo workflow"""
    try:
        result = demo_orchestrator.execute_workflow(workflow_request.task)
        
        return WorkflowResponse(
            status=result.get("status", "unknown"),
            message=result.get("message", "Demo workflow executed"),
            results=result.get("results"),
            error=result.get("error")
        )
    
    except Exception as e:
        return WorkflowResponse(
            status="error",
            message="Failed to execute demo workflow",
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
    """Execute demo workflow from HTML form"""
    try:
        # Build task string with additional parameters
        full_task = task
        if repository and pr_number:
            full_task += f" in repository {repository} PR #{pr_number}"
        if attendees:
            full_task += f" with attendees {attendees}"
        
        result = demo_orchestrator.execute_workflow(full_task)
        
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
        }
    ]
    
    return {"examples": examples}


if __name__ == "__main__":
    print("🚀 Starting Multi-Agent Orchestrator Demo")
    print("📝 Note: This is a demo version with simulated responses")
    print("🌐 Opening at: http://localhost:8000")
    
    uvicorn.run(
        "demo_main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
