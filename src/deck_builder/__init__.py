"""deck-builder: deterministic, template-driven PowerPoint decks."""

from importlib.metadata import version

# The version lives only in pyproject.toml; the installed package's metadata holds it.
__version__ = version("deck-builder")
