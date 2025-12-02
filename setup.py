#!/usr/bin/env python3
"""
Setup script for Photo Search Telegram Bot
"""
import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required!")
        sys.exit(1)
    print(f"✅ Python {sys.version.split()[0]} detected")

def create_env_file():
    """Create .env file from template if it doesn't exist."""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if not env_file.exists() and env_example.exists():
        print("📝 Creating .env file from template...")
        with open(env_example, 'r') as src:
            content = src.read()
        
        with open(env_file, 'w') as dst:
            dst.write(content)
        
        print("✅ .env file created. Please edit it with your credentials.")
        return True
    elif env_file.exists():
        print("✅ .env file already exists")
        return False
    else:
        print("⚠️ No .env.example found")
        return False

def install_dependencies():
    """Install Python dependencies."""
    print("📦 Installing Python dependencies...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def test_imports():
    """Test if all required packages can be imported."""
    print("🔍 Testing package imports...")
    required_packages = [
        'telegram',
        'google.cloud.vision', 
        'google.cloud.storage',
        'google.cloud.firestore',
        'PIL',
        'sentence_transformers',
        'chromadb',
        'numpy'
    ]
    
    failed_imports = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ❌ {package}")
            failed_imports.append(package)
    
    if failed_imports:
        print(f"❌ Failed to import: {', '.join(failed_imports)}")
        return False
    
    print("✅ All packages imported successfully")
    return True

def check_env_variables():
    """Check if required environment variables are set."""
    print("🔧 Checking environment variables...")
    
    required_vars = [
        'TELEGRAM_TOKEN',
        'GCP_PROJECT_ID',
        'GCS_BUCKET_NAME',
        'GOOGLE_APPLICATION_CREDENTIALS'
    ]
    
    # Load .env file
    env_file = Path(".env")
    if env_file.exists():
        from dotenv import load_dotenv
        load_dotenv()
    
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if not value or value.startswith('your_'):
            print(f"  ❌ {var}: Not set or using placeholder")
            missing_vars.append(var)
        else:
            print(f"  ✅ {var}: Set")
    
    if missing_vars:
        print(f"\n⚠️ Please set these variables in your .env file:")
        for var in missing_vars:
            print(f"   - {var}")
        return False
    
    return True

def main():
    """Main setup function."""
    print("🤖 Photo Search Telegram Bot Setup\n")
    
    # Check Python version
    check_python_version()
    
    # Create .env file
    env_created = create_env_file()
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    # Test imports
    if not test_imports():
        print("\n💡 Try running: pip install -r requirements.txt")
        sys.exit(1)
    
    # Check environment variables
    env_ok = check_env_variables()
    
    print("\n" + "="*50)
    if env_ok:
        print("✅ Setup completed successfully!")
        print("\n🚀 You can now run the bot with:")
        print("   python main.py")
    else:
        print("⚠️ Setup completed with warnings!")
        print("\n📝 Next steps:")
        print("1. Edit the .env file with your credentials")
        print("2. Set up Google Cloud credentials")
        print("3. Create a Telegram bot via @BotFather")
        print("4. Run: python main.py")
    
    print("\n📖 See README.md for detailed setup instructions")

if __name__ == "__main__":
    main()