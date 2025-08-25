"""
Google Calendar specialized agent using Agno
"""
import os
from agno import Agent, LLM
from datetime import datetime, timedelta
from tools.google_tools import google_tools


class CalendarAgent(Agent):
    def __init__(self):
        # Configure LLM for the agent
        llm = LLM(
            model=os.getenv("DEFAULT_LLM_MODEL", "gpt-4o-mini"),
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=0.1
        )
        
        super().__init__(
            name="Calendar Agent",
            role="Meeting and Calendar Manager",
            goal="Manage calendar events, schedule meetings, and coordinate availability",
            backstory="""You are a specialized agent responsible for all calendar and meeting operations.
            You can schedule meetings, check availability, manage calendar events, and coordinate between team members.
            You excel at finding optimal meeting times and creating well-structured meeting invitations.""",
            llm=llm,
            tools=[
                google_tools.get_calendar_events,
                google_tools.schedule_meeting
            ],
            verbose=True,
            allow_delegation=False
        )
    
    def find_next_available_slot(self, duration_minutes: int = 60, days_ahead: int = 7):
        """Find the next available time slot for a meeting"""
        events_result = self.get_calendar_events(days_ahead)
        
        if events_result.get("status") != "success":
            return events_result
        
        events = events_result.get("events", [])
        
        # Simple algorithm to find next available slot
        # Start from next hour
        now = datetime.now()
        start_time = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        
        # Check each hour for availability
        for i in range(24 * days_ahead):  # Check every hour for the next week
            potential_start = start_time + timedelta(hours=i)
            potential_end = potential_start + timedelta(minutes=duration_minutes)
            
            # Skip if outside business hours (9 AM - 6 PM)
            if potential_start.hour < 9 or potential_start.hour >= 18:
                continue
            
            # Skip weekends
            if potential_start.weekday() >= 5:
                continue
            
            # Check if this slot conflicts with existing events
            is_available = True
            for event in events:
                event_start = datetime.fromisoformat(event["start_time"].replace('Z', '+00:00')).replace(tzinfo=None)
                event_end = datetime.fromisoformat(event["end_time"].replace('Z', '+00:00')).replace(tzinfo=None)
                
                if (potential_start < event_end and potential_end > event_start):
                    is_available = False
                    break
            
            if is_available:
                return {
                    "status": "success",
                    "available_slot": {
                        "start_time": potential_start.isoformat(),
                        "end_time": potential_end.isoformat(),
                        "duration_minutes": duration_minutes
                    }
                }
        
        return {
            "status": "error",
            "error": "No available slots found in the specified time range"
        }
    
    def schedule_pr_review_meeting(self, pr_info: dict, attendees: list, duration: int = 60):
        """Schedule a meeting specifically for PR review"""
        # Find available slot
        slot_result = self.find_next_available_slot(duration)
        
        if slot_result.get("status") != "success":
            return slot_result
        
        slot = slot_result["available_slot"]
        
        # Create meeting title and description
        title = f"PR Review - {pr_info.get('title', 'Unknown PR')}"
        description = f"""
PR Review Meeting

Repository: {pr_info.get('repo', 'Unknown')}
PR Number: #{pr_info.get('pr_number', 'Unknown')}
Author: {pr_info.get('author', 'Unknown')}

Issues to discuss:
{chr(10).join(f"- {issue}" for issue in pr_info.get('issues_found', []))}

Please review the PR before the meeting.
"""
        
        # Schedule the meeting
        meeting_result = self.schedule_meeting(
            title=title,
            attendees=attendees,
            start_time=slot["start_time"],
            duration_minutes=duration,
            description=description
        )
        
        return meeting_result


# Initialize Calendar Agent
calendar_agent = CalendarAgent()
