"""Restore placeholders in provider output."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)
_PLACEHOLDER = re.compile(r"\[[A-Z0-9_]+_\d+\]")


def restore(text: str, mapping: dict[str, str]) -> str:
    """Restore known placeholders; preserve and warn about unknown ones."""
    found = set(_PLACEHOLDER.findall(text))
    for placeholder in found - mapping.keys():
        logger.warning("Provider output contained an unknown placeholder")
    return _PLACEHOLDER.sub(lambda match: mapping.get(match.group(0), match.group(0)), text)
