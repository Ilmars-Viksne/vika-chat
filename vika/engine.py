# vika/engine.py
from typing import Protocol
from itertools import cycle

class IConversationEngine(Protocol):
    """
    Defines the interface for a swappable conversation engine.
    This ensures any engine used by VikaUI has the required methods.
    """
    def get_response(self, user_input: str) -> str:
        """
        Generates a response from the assistant based on user input.
        """
        ...

class DemoConversationEngine:
    """
    A simple, standalone demonstration engine that cycles through predefined responses.
    """
    def __init__(self):
        self._responses = cycle([
            "This is the first demo response.",
            "Here is another placeholder answer.",
            "A third and final example response."
        ])

    def get_response(self, user_input: str) -> str:
        """
        Returns the next predefined response, ignoring the user input.
        """
        return next(self._responses)