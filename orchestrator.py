"""
Multi-Agent Orchestrator using Agno
"""
import json
import re
import os
from typing import Dict, List, Any
from agno import Agent, Crew, Task, Process, LLM
from agents.github_agent import github_agent
from agents.calendar_agent import calendar_agent
from agents.gmail_agent import gmail_agent


class MultiAgentOrchestrator:
    def __init__(self):
        self.github_agent = github_agent
        self.calendar_agent = calendar_agent
        self.gmail_agent = gmail_agent
        
        # Configure LLM for the coordinator
        coordinator_llm = LLM(
            model=os.getenv("DEFAULT_LLM_MODEL", "gpt-4o-mini"),
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=0.3  # Balanced temperature for coordination tasks
        )
        
        # Create a coordinator agent for complex workflows
        self.coordinator = Agent(
            name="Coordinator Agent",
            role="Workflow Coordinator",
            goal="Coordinate complex workflows across multiple agents and platforms",
            backstory="""You are the main coordinator responsible for orchestrating complex workflows
            that span multiple platforms and agents. You excel at breaking down complex requests into
            smaller tasks and coordinating between different specialized agents.""",
            llm=coordinator_llm,
            verbose=True,
            allow_delegation=True
        )
    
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
        
        # Extract names/attendees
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
    
    def execute_pr_review_workflow(self, repo_name: str, pr_number: int, attendees: List[str]) -> Dict[str, Any]:
        """Execute the complete PR review workflow"""
        workflow_results = {
            "status": "in_progress",
            "steps": [],
            "results": {}
        }
        
        try:
            # Step 1: Analyze PR
            workflow_results["steps"].append("Analyzing PR status")
            pr_analysis = self.github_agent.analyze_pr_issues(repo_name, pr_number)
            workflow_results["results"]["pr_analysis"] = pr_analysis
            
            if pr_analysis.get("error"):
                workflow_results["status"] = "error"
                workflow_results["error"] = pr_analysis["error"]
                return workflow_results
            
            # Step 2: Check if issues exist
            has_issues = pr_analysis.get("has_issues", False)
            workflow_results["results"]["has_issues"] = has_issues
            
            if not has_issues:
                workflow_results["status"] = "completed"
                workflow_results["message"] = "No issues found in PR - no meeting needed"
                return workflow_results
            
            # Step 3: Schedule meeting if issues found
            workflow_results["steps"].append("Scheduling review meeting")
            meeting_result = self.calendar_agent.schedule_pr_review_meeting(
                pr_info=pr_analysis,
                attendees=[f"{attendee}@example.com" for attendee in attendees]  # Convert names to emails
            )
            workflow_results["results"]["meeting"] = meeting_result
            
            if meeting_result.get("status") != "success":
                workflow_results["status"] = "partial_success"
                workflow_results["error"] = f"PR analyzed but meeting scheduling failed: {meeting_result.get('error')}"
                return workflow_results
            
            # Step 4: Send email notifications
            workflow_results["steps"].append("Sending notifications")
            email_result = self.gmail_agent.send_pr_notification(
                pr_info=pr_analysis,
                meeting_info=meeting_result,
                recipients=[f"{attendee}@example.com" for attendee in attendees]
            )
            workflow_results["results"]["notifications"] = email_result
            
            workflow_results["status"] = "completed"
            workflow_results["message"] = "PR review workflow completed successfully"
            
        except Exception as e:
            workflow_results["status"] = "error"
            workflow_results["error"] = str(e)
        
        return workflow_results
    
    def execute_email_meeting_workflow(self, max_emails: int = 20) -> Dict[str, Any]:
        """Check emails for meeting requests and create calendar events"""
        workflow_results = {
            "status": "in_progress",
            "steps": [],
            "results": {}
        }
        
        try:
            # Step 1: Check for meeting requests in emails
            workflow_results["steps"].append("Checking emails for meeting requests")
            meeting_requests = self.gmail_agent.check_for_meeting_requests(max_emails)
            workflow_results["results"]["meeting_requests"] = meeting_requests
            
            if meeting_requests.get("status") != "success":
                workflow_results["status"] = "error"
                workflow_results["error"] = meeting_requests.get("error")
                return workflow_results
            
            # Step 2: Process each meeting request
            requests = meeting_requests.get("meeting_requests", [])
            scheduled_meetings = []
            
            for request in requests:
                # Extract meeting details (simplified)
                title = f"Meeting: {request['subject']}"
                attendees = [request['sender']]  # Include sender as attendee
                
                # Find available slot
                slot_result = self.calendar_agent.find_next_available_slot(60)
                if slot_result.get("status") == "success":
                    slot = slot_result["available_slot"]
                    
                    # Schedule meeting
                    meeting_result = self.calendar_agent.schedule_meeting(
                        title=title,
                        attendees=attendees,
                        start_time=slot["start_time"],
                        duration_minutes=60,
                        description=f"Meeting based on email: {request['snippet']}"
                    )
                    
                    if meeting_result.get("status") == "success":
                        scheduled_meetings.append({
                            "email_subject": request["subject"],
                            "meeting": meeting_result
                        })
            
            workflow_results["results"]["scheduled_meetings"] = scheduled_meetings
            workflow_results["status"] = "completed"
            workflow_results["message"] = f"Processed {len(requests)} meeting requests, scheduled {len(scheduled_meetings)} meetings"
            
        except Exception as e:
            workflow_results["status"] = "error"
            workflow_results["error"] = str(e)
        
        return workflow_results
    
    def execute_workflow(self, user_input: str) -> Dict[str, Any]:
        """Main workflow execution method"""
        # Parse user intent
        intent = self.parse_intent(user_input)
        
        # Route to appropriate workflow
        if intent["workflow_type"] == "multi_platform":
            # Check for PR + meeting workflow
            if "github" in intent["platforms"] and "calendar" in intent["platforms"]:
                repo = intent["entities"].get("repository", "owner/repo")
                pr_num = intent["entities"].get("pr_number", 1)
                attendees = intent["entities"].get("attendees", ["team"])
                
                return self.execute_pr_review_workflow(repo, pr_num, attendees)
            
            # Check for email + calendar workflow
            elif "gmail" in intent["platforms"] and "calendar" in intent["platforms"]:
                return self.execute_email_meeting_workflow()
        
        # Single platform workflows
        elif "github" in intent["platforms"]:
            repo = intent["entities"].get("repository", "owner/repo")
            if intent["entities"].get("pr_number"):
                pr_analysis = self.github_agent.analyze_pr_issues(repo, intent["entities"]["pr_number"])
                return {"status": "completed", "results": {"pr_analysis": pr_analysis}}
            else:
                health = self.github_agent.get_repository_health(repo)
                return {"status": "completed", "results": {"repo_health": health}}
        
        elif "calendar" in intent["platforms"]:
            events = self.calendar_agent.get_calendar_events(7)
            return {"status": "completed", "results": {"calendar_events": events}}
        
        elif "gmail" in intent["platforms"]:
            emails = self.gmail_agent.get_recent_emails(10)
            return {"status": "completed", "results": {"recent_emails": emails}}
        
        # Default response
        return {
            "status": "error",
            "error": "Could not understand the request. Please specify GitHub, Calendar, or Gmail operations.",
            "intent_parsed": intent
        }


# Initialize the orchestrator
orchestrator = MultiAgentOrchestrator()
