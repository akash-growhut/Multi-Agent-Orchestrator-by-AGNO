"""
Google Calendar and Gmail tools for Agno agents
"""
import os
import pickle
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from agno import tool
from pydantic import BaseModel


class CalendarEvent(BaseModel):
    id: str
    summary: str
    start_time: str
    end_time: str
    attendees: List[str]
    location: Optional[str] = None


class EmailMessage(BaseModel):
    id: str
    thread_id: str
    subject: str
    sender: str
    date: str
    snippet: str


class GoogleTools:
    def __init__(self):
        self.SCOPES = [
            'https://www.googleapis.com/auth/calendar',
            'https://www.googleapis.com/auth/gmail.readonly',
            'https://www.googleapis.com/auth/gmail.send'
        ]
        self.creds = None
        self.calendar_service = None
        self.gmail_service = None
        
    def authenticate(self):
        """Authenticate with Google APIs"""
        # Check if we have stored credentials
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                self.creds = pickle.load(token)
        
        # If there are no (valid) credentials available, let the user log in
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                client_id = os.getenv('GOOGLE_CLIENT_ID')
                client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
                redirect_uri = os.getenv('GOOGLE_REDIRECT_URI', 'http://localhost:8000/auth/google/callback')
                
                if not client_id or not client_secret:
                    raise ValueError("Google OAuth credentials not configured")
                
                client_config = {
                    "web": {
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": [redirect_uri]
                    }
                }
                
                flow = Flow.from_client_config(client_config, self.SCOPES)
                flow.redirect_uri = redirect_uri
                
                # This will need to be handled by the web UI
                auth_url, _ = flow.authorization_url(prompt='consent')
                print(f"Please visit this URL to authorize the application: {auth_url}")
                return {"auth_required": True, "auth_url": auth_url}
        
        # Save the credentials for the next run
        with open('token.pickle', 'wb') as token:
            pickle.dump(self.creds, token)
        
        # Build the services
        self.calendar_service = build('calendar', 'v3', credentials=self.creds)
        self.gmail_service = build('gmail', 'v1', credentials=self.creds)
        
        return {"auth_required": False}

    @tool
    def get_calendar_events(self, days_ahead: int = 7) -> Dict:
        """
        Get upcoming calendar events.
        
        Args:
            days_ahead: Number of days ahead to look for events
            
        Returns:
            List of upcoming calendar events
        """
        try:
            if not self.calendar_service:
                auth_result = self.authenticate()
                if auth_result.get("auth_required"):
                    return auth_result
            
            # Get events from now to days_ahead from now
            now = datetime.utcnow().isoformat() + 'Z'
            future = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat() + 'Z'
            
            events_result = self.calendar_service.events().list(
                calendarId='primary',
                timeMin=now,
                timeMax=future,
                maxResults=20,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            event_list = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                attendees = [attendee.get('email', '') for attendee in event.get('attendees', [])]
                
                event_list.append({
                    "id": event['id'],
                    "summary": event.get('summary', 'No title'),
                    "start_time": start,
                    "end_time": end,
                    "attendees": attendees,
                    "location": event.get('location', '')
                })
            
            return {
                "status": "success",
                "events": event_list,
                "count": len(event_list)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }

    @tool
    def schedule_meeting(self, title: str, attendees: List[str], start_time: str, 
                        duration_minutes: int = 60, description: str = "") -> Dict:
        """
        Schedule a new calendar meeting.
        
        Args:
            title: Meeting title
            attendees: List of attendee email addresses
            start_time: Start time in ISO format (e.g., '2024-01-15T10:00:00')
            duration_minutes: Meeting duration in minutes
            description: Meeting description
            
        Returns:
            Created meeting information
        """
        try:
            if not self.calendar_service:
                auth_result = self.authenticate()
                if auth_result.get("auth_required"):
                    return auth_result
            
            # Calculate end time
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = start_dt + timedelta(minutes=duration_minutes)
            
            event = {
                'summary': title,
                'description': description,
                'start': {
                    'dateTime': start_dt.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': end_dt.isoformat(),
                    'timeZone': 'UTC',
                },
                'attendees': [{'email': email} for email in attendees],
                'conferenceData': {
                    'createRequest': {
                        'requestId': f"meet-{int(datetime.now().timestamp())}",
                        'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                    }
                }
            }
            
            created_event = self.calendar_service.events().insert(
                calendarId='primary',
                body=event,
                conferenceDataVersion=1
            ).execute()
            
            meet_link = ""
            if 'conferenceData' in created_event and 'entryPoints' in created_event['conferenceData']:
                for entry in created_event['conferenceData']['entryPoints']:
                    if entry['entryPointType'] == 'video':
                        meet_link = entry['uri']
                        break
            
            return {
                "status": "success",
                "event_id": created_event['id'],
                "event_url": created_event.get('htmlLink', ''),
                "meet_link": meet_link,
                "message": f"Meeting '{title}' scheduled successfully"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }

    @tool
    def get_recent_emails(self, max_results: int = 10, query: str = "") -> Dict:
        """
        Get recent Gmail messages.
        
        Args:
            max_results: Maximum number of emails to return
            query: Gmail search query (optional)
            
        Returns:
            List of recent email messages
        """
        try:
            if not self.gmail_service:
                auth_result = self.authenticate()
                if auth_result.get("auth_required"):
                    return auth_result
            
            # Get message list
            results = self.gmail_service.users().messages().list(
                userId='me',
                maxResults=max_results,
                q=query
            ).execute()
            
            messages = results.get('messages', [])
            
            email_list = []
            for message in messages:
                # Get message details
                msg = self.gmail_service.users().messages().get(
                    userId='me',
                    id=message['id']
                ).execute()
                
                headers = msg['payload'].get('headers', [])
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
                date = next((h['value'] for h in headers if h['name'] == 'Date'), '')
                
                email_list.append({
                    "id": msg['id'],
                    "thread_id": msg['threadId'],
                    "subject": subject,
                    "sender": sender,
                    "date": date,
                    "snippet": msg.get('snippet', '')
                })
            
            return {
                "status": "success",
                "emails": email_list,
                "count": len(email_list)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }

    @tool
    def send_email(self, to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> Dict:
        """
        Send an email via Gmail.
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body content
            cc: CC recipients (optional)
            bcc: BCC recipients (optional)
            
        Returns:
            Email sending result
        """
        try:
            if not self.gmail_service:
                auth_result = self.authenticate()
                if auth_result.get("auth_required"):
                    return auth_result
            
            import base64
            from email.mime.text import MIMEText
            
            message = MIMEText(body)
            message['to'] = to
            message['subject'] = subject
            if cc:
                message['cc'] = cc
            if bcc:
                message['bcc'] = bcc
            
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            send_result = self.gmail_service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            return {
                "status": "success",
                "message_id": send_result['id'],
                "message": f"Email sent successfully to {to}"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }


# Initialize Google tools
google_tools = GoogleTools()
