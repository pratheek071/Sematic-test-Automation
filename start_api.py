"""
FastAPI Server Startup Script
CRITICAL: Reload is DISABLED by default to prevent test execution interruptions.
"""
import os
import sys
import uvicorn
from uvicorn import Config, Server

if __name__ == "__main__":
    print("=" * 60)
    print("Starting AI Test Automation API Server")
    print("=" * 60)
    print("\nAPI Documentation:")
    print("  - Swagger UI: http://localhost:8000/docs")
    print("  - ReDoc:      http://localhost:8000/redoc")
    print("\nServer running on: http://localhost:8000")
    print("=" * 60)
    print()
    
    # CRITICAL: Force reload to False - never enable it by default
    # Reload kills test subprocesses when files change, breaking test execution
    enable_reload = os.environ.get("ENABLE_RELOAD", "0").lower() in ("1", "true", "yes")
    
    if enable_reload:
        print("⚠️  WARNING: Reload mode ENABLED via ENABLE_RELOAD environment variable!")
        print("   Test execution WILL BE INTERRUPTED when files change!")
        print("   To disable: Remove ENABLE_RELOAD or set ENABLE_RELOAD=0\n")
        reload_excludes = [
            "features/**",
            "test_results/**",
            "**/*.feature",
            "**/*_steps.py",
            "**/task_storage.json",
            "**/__pycache__/**",
            "**/screenshots/**"
        ]
        config = Config(
            "api.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            reload_excludes=reload_excludes,
            reload_delay=0.0,
            workers=1,
            log_level="info"
        )
    else:
        print("✓ Reload mode DISABLED - tests will run without interruption")
        print("  (Restart server manually after code changes)")
        print("  (Browser windows will be visible when headless=false)\n")
        
        # Use Config object to explicitly disable reload
        # This ensures no file watching happens
        config = Config(
            "api.main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  # EXPLICITLY False - no file watching
            workers=1,
            log_level="info"
        )
    
    # Double-check reload is disabled
    if not enable_reload:
        if config.reload:
            print("ERROR: Reload is still enabled! This will break test execution!")
            print("Forcing reload=False...")
            config.reload = False
            sys.exit(1)
        print("✓ Verified: reload=False (no file watching)")
        print("✓ Server will NOT reload when files change\n")
    
    # Create and run server
    server = Server(config)
    server.run()

