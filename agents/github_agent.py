"""
GitHub specialized agent using Agno
"""
import os
from agno import Agent, LLM
from tools.github_tools import github_tools


class GitHubAgent(Agent):
    def __init__(self):
        # Configure LLM for the agent
        llm = LLM(
            model=os.getenv("DEFAULT_LLM_MODEL", "gpt-4o-mini"),
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=0.1  # Lower temperature for more deterministic responses
        )
        
        super().__init__(
            name="GitHub Agent",
            role="GitHub Repository Manager",
            goal="Monitor and manage GitHub repositories, pull requests, and issues",
            backstory="""You are a specialized agent responsible for all GitHub-related operations. 
            You can check pull request status, monitor issues, list repositories, and interact with GitHub APIs.
            You excel at identifying problems in PRs and providing detailed status reports.""",
            llm=llm,
            tools=[
                github_tools.check_pr_status,
                github_tools.list_open_prs,
                github_tools.get_repo_issues,
                github_tools.create_issue_comment
            ],
            verbose=True,
            allow_delegation=False
        )
    
    def analyze_pr_issues(self, repo_name: str, pr_number: int):
        """Analyze a PR and return detailed issue information"""
        result = self.check_pr_status(repo_name, pr_number)
        
        if result.get("status") == "success":
            pr_info = result.get("pr_info", {})
            has_issues = result.get("has_issues", False)
            
            analysis = {
                "pr_number": pr_number,
                "repo": repo_name,
                "title": pr_info.get("title", ""),
                "author": pr_info.get("author", ""),
                "has_issues": has_issues,
                "issues_found": []
            }
            
            if pr_info.get("has_conflicts"):
                analysis["issues_found"].append("Merge conflicts detected")
            
            if pr_info.get("failing_checks"):
                analysis["issues_found"].extend(pr_info["failing_checks"])
            
            if pr_info.get("comments_count", 0) > 10:
                analysis["issues_found"].append(f"High number of comments ({pr_info['comments_count']})")
            
            return analysis
        
        return {"error": result.get("error", "Unknown error")}
    
    def get_repository_health(self, repo_name: str):
        """Get overall repository health status"""
        prs_result = self.list_open_prs(repo_name, 20)
        issues_result = self.get_repo_issues(repo_name, "open", 20)
        
        health_report = {
            "repo": repo_name,
            "open_prs": prs_result.get("count", 0),
            "open_issues": issues_result.get("count", 0),
            "alerts": []
        }
        
        # Add alerts based on repository status
        if health_report["open_prs"] > 15:
            health_report["alerts"].append("High number of open PRs")
        
        if health_report["open_issues"] > 25:
            health_report["alerts"].append("High number of open issues")
        
        return health_report


# Initialize GitHub Agent
github_agent = GitHubAgent()
