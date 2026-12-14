"""The adapters that exist. Add a module here when it is built."""
from . import agy, claude_cli, codex, openai_compat

ADAPTERS = {"agy": agy, "claude": claude_cli, "codex": codex}  # can run a case
JUDGES = {**ADAPTERS, "openai-compat": openai_compat}
