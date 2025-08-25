"""
Custom GitHub tools for Agno agents
"""
import os
from typing import Dict, List, Optional
from github import Github
from agno import tool
from pydantic import BaseModel


class PRInfo(BaseModel):
    number: int
    title: str
    state: str
    author: str
    reviewers: List[str]
    has_conflicts: bool
    failing_checks: List[str]
    comments_count: int


class IssueInfo(BaseModel):
    number: int
    title: str
    state: str
    author: str
    labels: List[str]
    assignees: List[str]


class GitHubTools:
    def __init__(self):
        self.github_token = os.getenv("GITHUB_TOKEN")
        if not self.github_token:
            raise ValueError("GITHUB_TOKEN environment variable is required")
        self.github = Github(self.github_token)

    @tool
    def check_pr_status(self, repo_name: str, pr_number: int) -> Dict:
        """
        Check the status of a GitHub Pull Request including conflicts, failing checks, and reviews.
        
        Args:
            repo_name: Repository name in format 'owner/repo'
            pr_number: Pull request number
            
        Returns:
            Dictionary with PR status information
        """
        try:
            repo = self.github.get_repo(repo_name)
            pr = repo.get_pull(pr_number)
            
            # Check for failing status checks
            failing_checks = []
            if pr.head.sha:
                statuses = repo.get_commit(pr.head.sha).get_statuses()
                for status in statuses:
                    if status.state in ['failure', 'error']:
                        failing_checks.append(f"{status.context}: {status.description}")
            
            # Get reviewers
            reviewers = [review.user.login for review in pr.get_reviews()]
            
            pr_info = PRInfo(
                number=pr.number,
                title=pr.title,
                state=pr.state,
                author=pr.user.login,
                reviewers=reviewers,
                has_conflicts=pr.mergeable is False,
                failing_checks=failing_checks,
                comments_count=pr.comments + pr.review_comments
            )
            
            return {
                "status": "success",
                "pr_info": pr_info.dict(),
                "has_issues": bool(failing_checks or pr.mergeable is False),
                "issues_summary": f"Conflicts: {pr.mergeable is False}, Failing checks: {len(failing_checks)}"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }

    @tool
    def list_open_prs(self, repo_name: str, limit: int = 10) -> Dict:
        """
        List open pull requests in a repository.
        
        Args:
            repo_name: Repository name in format 'owner/repo'
            limit: Maximum number of PRs to return
            
        Returns:
            List of open pull requests
        """
        try:
            repo = self.github.get_repo(repo_name)
            prs = repo.get_pulls(state='open')
            
            pr_list = []
            for i, pr in enumerate(prs):
                if i >= limit:
                    break
                pr_list.append({
                    "number": pr.number,
                    "title": pr.title,
                    "author": pr.user.login,
                    "created_at": pr.created_at.isoformat(),
                    "url": pr.html_url
                })
            
            return {
                "status": "success",
                "prs": pr_list,
                "count": len(pr_list)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }

    @tool
    def get_repo_issues(self, repo_name: str, state: str = "open", limit: int = 10) -> Dict:
        """
        Get issues from a GitHub repository.
        
        Args:
            repo_name: Repository name in format 'owner/repo'
            state: Issue state ('open', 'closed', 'all')
            limit: Maximum number of issues to return
            
        Returns:
            List of repository issues
        """
        try:
            repo = self.github.get_repo(repo_name)
            issues = repo.get_issues(state=state)
            
            issue_list = []
            for i, issue in enumerate(issues):
                if i >= limit:
                    break
                if not issue.pull_request:  # Exclude PRs from issues
                    issue_list.append({
                        "number": issue.number,
                        "title": issue.title,
                        "state": issue.state,
                        "author": issue.user.login,
                        "labels": [label.name for label in issue.labels],
                        "assignees": [assignee.login for assignee in issue.assignees],
                        "created_at": issue.created_at.isoformat(),
                        "url": issue.html_url
                    })
            
            return {
                "status": "success",
                "issues": issue_list,
                "count": len(issue_list)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }

    @tool
    def create_issue_comment(self, repo_name: str, issue_number: int, comment: str) -> Dict:
        """
        Add a comment to a GitHub issue or PR.
        
        Args:
            repo_name: Repository name in format 'owner/repo'
            issue_number: Issue or PR number
            comment: Comment text to add
            
        Returns:
            Comment creation result
        """
        try:
            repo = self.github.get_repo(repo_name)
            issue = repo.get_issue(issue_number)
            comment_obj = issue.create_comment(comment)
            
            return {
                "status": "success",
                "comment_id": comment_obj.id,
                "comment_url": comment_obj.html_url,
                "message": f"Comment added to issue/PR #{issue_number}"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }


# Initialize GitHub tools
github_tools = GitHubTools()
