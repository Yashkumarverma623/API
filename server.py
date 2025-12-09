#!/usr/bin/env python3
"""
SIH Backend Server
Initializes and runs the Flask API server with all current API features enabled.
"""

import os
import sys
from api import app

def main():
    """
    Main entry point for the server
    """
    # Set default host and port
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('DEBUG', 'False').lower() == 'true'
    
    print("=" * 50)
    print("SIH Backend Server")
    print("=" * 50)
    print(f"Starting server on {host}:{port}")
    print(f"Debug mode: {debug}")
    print("=" * 50)
    
    # Run the Flask app
    app.run(host=host, port=port, debug=debug)

if __name__ == "__main__":
    main()