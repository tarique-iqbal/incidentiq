class ToolExecutionError(Exception):
    """Raised when a tool fails to complete, e.g. due to an infrastructure error."""

    def __init__(self, tool_name: str, message: str) -> None:
        super().__init__(f"{tool_name}: {message}")
        self.tool_name = tool_name


class ToolTimeoutError(ToolExecutionError):
    """Raised when a tool call exceeds its timeout budget."""
