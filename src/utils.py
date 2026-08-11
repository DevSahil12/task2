"""
utils.py
--------
Shared helpers: logging setup and a `safe_step` decorator/context manager
used everywhere in this pipeline so that one failing analysis step
(bad column, unexpected dtype, empty dataframe, etc.) never crashes the
whole run -- it gets logged and the pipeline continues, and the failure
is recorded so it shows up in the final report instead of being silently
swallowed.
"""

import functools
import logging
import os
import sys

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outputs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_PATH = os.path.join(LOG_DIR, "pipeline.log")


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
                             datefmt="%Y-%m-%d %H:%M:%S")

    fh = logging.FileHandler(LOG_PATH)
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    sh = logging.StreamHandler(sys.stdout)
    sh.setLevel(logging.INFO)
    sh.setFormatter(fmt)

    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


class StepFailure(Exception):
    """Raised (and caught) when a single analysis step fails but the
    pipeline should continue with the rest of the steps."""
    pass


def safe_step(step_name: str, logger: logging.Logger, failures: list, default=None):
    """
    Decorator that wraps an analysis function so that:
      - success is logged
      - failure is logged with full context, recorded in `failures`,
        and the wrapped function returns `default` instead of crashing
        the rest of the pipeline.
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                logger.info(f"START  step='{step_name}'")
                result = fn(*args, **kwargs)
                logger.info(f"OK     step='{step_name}'")
                return result
            except Exception as exc:  # noqa: BLE001 - intentional broad catch at pipeline boundary
                logger.error(f"FAILED step='{step_name}' error={exc!r}", exc_info=True)
                failures.append({"step": step_name, "error": repr(exc)})
                return default
        return wrapper
    return decorator
