"""Database operations for signals."""
import json
import logging
from functools import lru_cache
from typing import List, Dict
from core.config import get_config

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def load_signals() -> List[Dict]:
    """Load and cache signals from JSON file."""
    settings = get_config()
    logger.debug("Loading signals from %s", settings.data_path)
    with open(settings.data_path, "r") as f:
        return json.load(f)
