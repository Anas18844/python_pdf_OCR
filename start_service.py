#!/usr/bin/env python3
"""
Startup script for Mistral OCR Flask Service
Handles dependency installation, environment setup, and service startup.
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

def run_command(command, description=""):
    """Run a command and handle errors."""
    try:
        print(f"Running: {description or command}")
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        if e.stderr:
            print(f"Error output: {e.stderr}")
        return False

def install_dependencies():
    """Install required dependencies."""
    print("Installing dependencies...")
    
    # Check if pip is available
    if not run_command("pip --version", "Checking pip installation"):
        print("Error: pip is not available. Please install pip first.")
        return False
    
    # Install requirements
    if os.path.exists("requirements.txt"):
        if not run_command("pip install -r requirements.txt", "Installing from requirements.txt"):
            print("Warning: Some dependencies might not have been installed correctly.")
    else:
        print("requirements.txt not found. Installing core dependencies...")
        core_deps = [
            "flask>=3.0.3",
            "flask-cors>=4.0.1",
            "mistralai>=1.9.7",
            "python-dotenv>=1.0.1",
            "requests>=2.32.3"
        ]
        for dep in core_deps:
            run_command(f"pip install {dep}", f"Installing {dep}")
    
    return True

def setup_environment():
    """Setup required directories and environment."""
    print("Setting up environment...")
    
    # Create required directories
    dirs_to_create = [
        "temp_uploads",
        "logs",
        "docs_import",
        "docs_exports"
    ]
    
    for dir_name in dirs_to_create:
        os.makedirs(dir_name, exist_ok=True)
        print(f"Created/verified directory: {dir_name}")
    
    # Check .env file
    if not os.path.exists(".env"):
        print("Warning: .env file not found. Please create it with required configuration.")
        print("Required variables: MISTRAL_API_KEY")
        return False
    
    # Load and validate environment
    from dotenv import load_dotenv
    load_dotenv()
    
    if not os.getenv("MISTRAL_API_KEY"):
        print("Error: MISTRAL_API_KEY not set in .env file")
        return False
    
    print("Environment setup completed successfully!")
    return True

def start_flask_service():
    """Start the Flask service."""
    print("Starting Flask OCR Service...")
    
    # Import and run the Flask app
    try:
        os.system("python app_enhanced.py")
    except KeyboardInterrupt:
        print("\nService stopped by user.")
    except Exception as e:
        print(f"Error starting service: {e}")

def start_with_ngrok():
    """Start the service with ngrok tunnel."""
    try:
        from pyngrok import ngrok
        from dotenv import load_dotenv
        
        load_dotenv()
        
        # Set up ngrok auth if provided
        auth_token = os.getenv("NGROK_AUTH_TOKEN")
        if auth_token:
            ngrok.set_auth_token(auth_token)
        
        port = int(os.getenv("FLASK_PORT", 5000))
        
        # Start ngrok tunnel
        public_url = ngrok.connect(port)
        print(f"\nngrok tunnel started: {public_url}")
        print(f"Local URL: http://localhost:{port}")
        print(f"Public URL: {public_url}")
        print("\nEndpoints:")
        print(f"  Health Check: {public_url}/health")
        print(f"  OCR Process: {public_url}/ocr/process")
        print(f"  OCR Process URL: {public_url}/ocr/process-url")
        print(f"  Batch Status: {public_url}/ocr/batch-status")
        print("\nPress Ctrl+C to stop the service and close the tunnel.")
        
        # Start Flask service
        start_flask_service()
        
    except ImportError:
        print("pyngrok not installed. Run: pip install pyngrok")
        return False
    except Exception as e:
        print(f"Error starting ngrok: {e}")
        return False

def main():
    """Main startup function."""
    print("=" * 60)
    print("Mistral OCR Flask Service Startup")
    print("=" * 60)
    
    # Parse command line arguments
    use_ngrok = "--ngrok" in sys.argv
    skip_deps = "--skip-deps" in sys.argv
    
    # Install dependencies
    if not skip_deps:
        if not install_dependencies():
            print("Failed to install dependencies. Use --skip-deps to skip this step.")
            sys.exit(1)
    
    # Setup environment
    if not setup_environment():
        print("Environment setup failed. Please check your configuration.")
        sys.exit(1)
    
    # Start service
    if use_ngrok:
        start_with_ngrok()
    else:
        port = os.getenv("FLASK_PORT", "5000")
        print(f"\nStarting service on http://localhost:{port}")
        print("\nEndpoints:")
        print(f"  Health Check: http://localhost:{port}/health")
        print(f"  OCR Process: http://localhost:{port}/ocr/process")
        print(f"  OCR Process URL: http://localhost:{port}/ocr/process-url")
        print(f"  Batch Status: http://localhost:{port}/ocr/batch-status")
        print("\nPress Ctrl+C to stop the service.")
        start_flask_service()

if __name__ == "__main__":
    main()