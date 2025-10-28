#!/usr/bin/env python3
"""
Test logging configuration
"""
import sys
import os

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

# Import the app to trigger logging configuration
import app

import logging

# Get a logger like the auth route does
logger = logging.getLogger(__name__)

print("Testing logging...")
logger.info("This is an INFO message")
logger.debug("This is a DEBUG message")
logger.warning("This is a WARNING message")
logger.error("This is an ERROR message")

# Also test the root logger
logging.info("Root logger INFO message")
logging.debug("Root logger DEBUG message")

print("Logging test complete. Check the logs directory.")