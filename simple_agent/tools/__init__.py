"""
Tools package — re-exports all tool modules and provides build_registry().
"""

from simple_agent.tools import read_file, write_file, edit_file, bash, list_dir, grep


def build_registry():
    """Build and return a ToolRegistry populated with all built-in tools."""
    from simple_agent.tool_registry import ToolRegistry
    registry = ToolRegistry()
    for module in (read_file, write_file, edit_file, bash, list_dir, grep):
        registry.register(module.HANDLER, module.SCHEMA)
    return registry
