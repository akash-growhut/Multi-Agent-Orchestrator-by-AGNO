"""
Gmail specialized agent using Agno
"""
import os
from agno import Agent, LLM
from tools.google_tools import google_tools


class GmailAgent(Agent):
    def __init__(self):
        # Configure LLM for the agent
        llm = LLM(
            model=os.getenv("DEFAULT_LLM_MODEL", "gpt-4o-mini"),
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=0.2  # Slightly higher for more creative email writing
        )
        
        super().__init__(
            name="Gmail Agent",
            role="Email Communication Manager",
            goal="Manage email communications, send notifications, and process email requests",
            backstory="""You are a specialized agent responsible for all email operations.
            You can read emails, send messages, filter important communications, and create email notifications.
            You excel at crafting professional emails and managing email workflows.""",
            llm=llm,
            tools=[
                google_tools.get_recent_emails,
                google_tools.send_email
            ],
            verbose=True,
            allow_delegation=False
        )
    
    def send_pr_notification(self, pr_info: dict, meeting_info: dict, recipients: list):
        """Send email notification about PR issues and scheduled meeting"""
        subject = f"PR Review Required - {pr_info.get('title', 'Unknown PR')}"
        
        body = f"""
Hi team,

A pull request requires your attention and a review meeting has been scheduled.

PR Details:
- Repository: {pr_info.get('repo', 'Unknown')}
- PR #{pr_info.get('pr_number', 'Unknown')}: {pr_info.get('title', 'Unknown PR')}
- Author: {pr_info.get('author', 'Unknown')}

Issues Identified:
{chr(10).join(f"• {issue}" for issue in pr_info.get('issues_found', []))}

Meeting Details:
- Meeting: {meeting_info.get('event_url', 'Calendar invite sent')}
- Google Meet: {meeting_info.get('meet_link', 'Link will be provided')}

Please review the PR before the meeting and come prepared with your feedback.

Best regards,
Multi-Agent Orchestrator
"""
        
        results = []
        for recipient in recipients:
            result = self.send_email(
                to=recipient,
                subject=subject,
                body=body
            )
            results.append(result)
        
        return {
            "status": "success",
            "emails_sent": len([r for r in results if r.get("status") == "success"]),
            "total_recipients": len(recipients),
            "results": results
        }
    
    def send_workflow_summary(self, workflow_summary: dict, recipient: str):
        """Send a summary of completed workflow to the user"""
        subject = "Workflow Execution Summary"
        
        body = f"""
Workflow Execution Summary

Task: {workflow_summary.get('original_request', 'Unknown task')}

Actions Completed:
{chr(10).join(f"• {action}" for action in workflow_summary.get('actions_completed', []))}

Results:
{chr(10).join(f"• {result}" for result in workflow_summary.get('results', []))}

Status: {workflow_summary.get('status', 'Unknown')}

If you have any questions about this workflow execution, please let me know.

Best regards,
Multi-Agent Orchestrator
"""
        
        return self.send_email(
            to=recipient,
            subject=subject,
            body=body
        )
    
    def check_for_meeting_requests(self, max_emails: int = 20):
        """Check recent emails for meeting requests"""
        emails_result = self.get_recent_emails(max_emails, "meeting OR schedule OR call")
        
        if emails_result.get("status") != "success":
            return emails_result
        
        emails = emails_result.get("emails", [])
        meeting_requests = []
        
        # Simple keyword-based detection
        meeting_keywords = ["meeting", "schedule", "call", "discuss", "review", "sync"]
        
        for email in emails:
            subject_lower = email.get("subject", "").lower()
            snippet_lower = email.get("snippet", "").lower()
            
            if any(keyword in subject_lower or keyword in snippet_lower for keyword in meeting_keywords):
                meeting_requests.append({
                    "email_id": email["id"],
                    "subject": email["subject"],
                    "sender": email["sender"],
                    "date": email["date"],
                    "snippet": email["snippet"]
                })
        
        return {
            "status": "success",
            "meeting_requests": meeting_requests,
            "count": len(meeting_requests)
        }


# Initialize Gmail Agent
gmail_agent = GmailAgent()
