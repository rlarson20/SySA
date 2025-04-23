import logging
import os

def setup_logging(level: str = "INFO") -> None:
    """
    Configures basic logging for the application.

    Logs to standard output with a predefined format.
    The logging level can be set via the LOG_LEVEL environment variable
    or passed as an argument.

    Args:
        level: The minimum logging level (e.g., "DEBUG", "INFO", "WARNING").
               Defaults to "INFO".
    """
    log_level_env = os.environ.get("LOG_LEVEL", level).upper()
    numeric_level = getattr(logging, log_level_env, None)
    if not isinstance(numeric_level, int):
        logging.warning(f"Invalid log level: {log_level_env}. Defaulting to INFO.")
        numeric_level = logging.INFO

    # Basic configuration - logs to stderr by default
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Example of getting a logger after setup
    # logger = logging.getLogger(__name__)
    # logger.info("Logging configured successfully.")

if __name__ == "__main__":
    # Example usage: Call this early in your application's entry point
    setup_logging()
    logger = logging.getLogger("sysa.config.logging_config_test")
    logger.debug("This is a debug message.")
    logger.info("This is an info message.")
    logger.warning("This is a warning message.")
    logger.error("This is an error message.")
    logger.critical("This is a critical message.")

# To use this in other modules:
# import logging
# from sysa.config.logging_config import setup_logging # Call this once at startup
#
# logger = logging.getLogger(__name__)
# logger.info("Message from another module.")
