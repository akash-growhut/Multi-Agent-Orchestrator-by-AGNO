"""
Setup script to install dependencies and configure the Multi-Agent Orchestrator
"""
import subprocess
import sys
import os


def install_requirements():
    """Install required packages"""
    print("🔄 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        return False
    return True


def check_environment():
    """Check if environment variables are configured"""
    print("\n🔧 Checking environment configuration...")
    
    required_vars = [
        "GITHUB_TOKEN",
        "GOOGLE_CLIENT_ID", 
        "GOOGLE_CLIENT_SECRET"
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var) or os.getenv(var) == f"your_{var.lower()}_here":
            missing_vars.append(var)
    
    if missing_vars:
        print(f"⚠️  Missing environment variables: {', '.join(missing_vars)}")
        print("📝 Please configure them in the .env file")
        return False
    else:
        print("✅ Environment configuration looks good!")
        return True


def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating necessary directories...")
    
    dirs = ["templates", "static", "tools", "agents"]
    for dir_name in dirs:
        os.makedirs(dir_name, exist_ok=True)
    
    print("✅ Directories created successfully!")


def main():
    """Main setup function"""
    print("🚀 Setting up Multi-Agent Orchestrator...")
    
    # Create directories
    create_directories()
    
    # Install dependencies
    if not install_requirements():
        print("❌ Setup failed during dependency installation")
        return
    
    # Check environment
    env_ok = check_environment()
    
    print("\n" + "="*50)
    print("🎉 Setup completed!")
    print("="*50)
    
    if not env_ok:
        print("\n⚠️  IMPORTANT: Before running the application:")
        print("1. Configure your API credentials in the .env file")
        print("2. Get a GitHub Personal Access Token")
        print("3. Set up Google OAuth credentials")
        print("\nSee README.md for detailed setup instructions.")
    else:
        print("\n✅ Your system is ready to run!")
        print("Run: python main.py")
        print("Then open: http://localhost:8000")


if __name__ == "__main__":
    main()
