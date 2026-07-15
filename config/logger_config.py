import os
import sys

from loguru import logger

from config.constants import LOG_DIR

logger.remove()

minimum_log_level = "DEBUG"

# Terminal output without tracebacks.
# Must be stderr: stdout is reserved for the MCP stdio protocol.
logger.add(sys.stderr, level=minimum_log_level, backtrace=False, diagnose=False)


# Configuration of logging to a file
logger.add(
    os.path.join(LOG_DIR, "app.log"),
    rotation="500 MB",  # Rotate when file reaches 500 MB
    retention="10 days",  # Keep logs for 10 days
    compression="zip",  # Compress rotated logs
    level=minimum_log_level,
    backtrace=True,
    diagnose=True,
)

# Configuration of logging errors to a file
logger.add(
    os.path.join(LOG_DIR, "error.log"),
    rotation="100 MB",  # Rotate when file reaches 100 MB
    retention="30 days",  # Keep error logs longer
    compression="zip",
    level="ERROR",
    backtrace=True,
    diagnose=True,
)
