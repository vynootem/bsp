# run.py - Entry point to run the application
import subprocess
import sys
import os

def check_requirements():
    """Check if required packages are installed"""
    try:
        import streamlit
        import pandas
        import pymysql
        print("✅ All required packages found")
        return True
    except ImportError as e:
        print(f"❌ Missing package: {e}")
        print("\nPlease install requirements with:")
        print("pip install -r requirements.txt")
        return False

def create_folders():
    """Create required folders if they don't exist"""
    folders = ['data/uploads', 'data/exports', 'data/cache', 'logs', 'reports']
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
    print("✅ Folders created")

def main():
    print("=" * 50)
    print("🏭 Bhilai Steel Plant - Procurement Analytics")
    print("=" * 50)
    
    # Create folders
    create_folders()
    
    # Check requirements
    if not check_requirements():
        sys.exit(1)
    
    # Run the app
    print("\n🚀 Starting Streamlit app...")
    print("📱 Open http://localhost:8501 in your browser")
    print("=" * 50)
    
    subprocess.run(["streamlit", "run", "app/main.py", "--server.port=8501"])

if __name__ == "__main__":
    main()