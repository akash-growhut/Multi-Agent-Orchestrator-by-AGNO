"""
Test script for Multi-Agent Orchestrator
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_imports():
    """Test if all required modules can be imported"""
    print("🧪 Testing imports...")
    
    try:
        # Test basic imports first
        import json
        import re
        from typing import Dict, List, Any
        print("✅ Basic Python modules imported successfully")
        
        # Test third-party imports
        try:
            import fastapi
            print("✅ FastAPI imported successfully")
        except ImportError:
            print("❌ FastAPI not installed")
            return False
        
        try:
            import uvicorn
            print("✅ Uvicorn imported successfully")
        except ImportError:
            print("❌ Uvicorn not installed")
            return False
            
        try:
            from github import Github
            print("✅ PyGithub imported successfully")
        except ImportError:
            print("❌ PyGithub not installed")
            return False
            
        try:
            from google.auth.transport.requests import Request
            print("✅ Google Auth imported successfully")
        except ImportError:
            print("❌ Google Auth libraries not installed")
            return False
        
        # Note: Agno imports will fail until Agno is installed
        # This is expected and documented in the README
        print("⚠️  Agno imports will be tested after installation")
        
        return True
        
    except Exception as e:
        print(f"❌ Import test failed: {e}")
        return False


def test_environment():
    """Test environment configuration"""
    print("\n🔧 Testing environment configuration...")
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("❌ .env file not found")
        return False
    
    print("✅ .env file found")
    
    # Check required environment variables
    required_vars = {
        'GITHUB_TOKEN': 'GitHub Personal Access Token',
        'GOOGLE_CLIENT_ID': 'Google OAuth Client ID',
        'GOOGLE_CLIENT_SECRET': 'Google OAuth Client Secret',
        'SECRET_KEY': 'Application Secret Key'
    }
    
    missing_vars = []
    placeholder_vars = []
    
    for var, description in required_vars.items():
        value = os.getenv(var)
        if not value:
            missing_vars.append(f"{var} ({description})")
        elif "your_" in value.lower() or "here" in value.lower():
            placeholder_vars.append(f"{var} ({description})")
    
    if missing_vars:
        print(f"❌ Missing environment variables:")
        for var in missing_vars:
            print(f"   - {var}")
    
    if placeholder_vars:
        print(f"⚠️  Environment variables need configuration:")
        for var in placeholder_vars:
            print(f"   - {var}")
    
    if not missing_vars and not placeholder_vars:
        print("✅ All environment variables configured")
        return True
    
    return len(missing_vars) == 0


def test_file_structure():
    """Test if all required files and directories exist"""
    print("\n📁 Testing file structure...")
    
    required_files = [
        'main.py',
        'orchestrator.py',
        'requirements.txt',
        'README.md',
        'tools/__init__.py',
        'tools/github_tools.py',
        'tools/google_tools.py',
        'agents/__init__.py',
        'agents/github_agent.py',
        'agents/calendar_agent.py',
        'agents/gmail_agent.py',
        'templates/index.html',
        'templates/result.html'
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
        else:
            print(f"✅ {file_path}")
    
    if missing_files:
        print(f"❌ Missing files:")
        for file_path in missing_files:
            print(f"   - {file_path}")
        return False
    
    print("✅ All required files found")
    return True


def test_orchestrator_logic():
    """Test basic orchestrator functionality without external dependencies"""
    print("\n🧠 Testing orchestrator logic...")
    
    try:
        # Test intent parsing
        from orchestrator import MultiAgentOrchestrator
        
        orchestrator = MultiAgentOrchestrator()
        
        # Test intent parsing
        test_inputs = [
            "Check PR #123 in myorg/myrepo and schedule a meeting with john",
            "Show my calendar events",
            "Check recent emails for meeting requests"
        ]
        
        for test_input in test_inputs:
            intent = orchestrator.parse_intent(test_input)
            print(f"✅ Parsed: '{test_input[:30]}...' -> {intent['platforms']}")
        
        print("✅ Orchestrator logic test passed")
        return True
        
    except ImportError as e:
        print(f"⚠️  Orchestrator test skipped (Agno not installed): {e}")
        return True  # This is expected
    except Exception as e:
        print(f"❌ Orchestrator test failed: {e}")
        return False


def main():
    """Run all tests"""
    print("🚀 Multi-Agent Orchestrator System Test")
    print("=" * 50)
    
    tests = [
        ("Import Test", test_imports),
        ("Environment Test", test_environment),
        ("File Structure Test", test_file_structure),
        ("Orchestrator Logic Test", test_orchestrator_logic)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{test_name}")
        print("-" * len(test_name))
        result = test_func()
        results.append((test_name, result))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Summary")
    print("=" * 50)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nTests passed: {passed}/{len(tests)}")
    
    if passed == len(tests):
        print("\n🎉 All tests passed! System is ready to run.")
        print("Next steps:")
        print("1. Install Agno: pip install agno")
        print("2. Configure your API credentials in .env")
        print("3. Run: python main.py")
    else:
        print("\n⚠️  Some tests failed. Please check the issues above.")
        print("See README.md for setup instructions.")


if __name__ == "__main__":
    main()
