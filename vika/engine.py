# vika/engine.py
from typing import Protocol
from itertools import cycle

# --- Local Imports ---
# The engine now needs to know about the data structures it's handling.
from .data import Conversation 

class IConversationEngine(Protocol):
    """
    Defines the interface for a swappable, context-aware conversation engine.
    """
    def get_response(self, conversation: Conversation) -> str:
        """
        Generates a response from the assistant based on the full conversation context.

        Args:
            conversation (Conversation): The entire conversation object, including all
                                         previous messages.

        Returns:
            str: The assistant's generated response string.
        """
        ...

class DemoConversationEngine:
    """
    A demonstration engine that uses the conversation context to provide a response.
    """
    def __init__(self):
        self._placeholder_responses = cycle([
            "Interesting point. Could you elaborate?",
            "I see. What else can I help you with?",
            "Thank you for sharing. Let's continue.",
            "That's a good question. Let me think..."
        ])

    def get_response(self, conversation: Conversation) -> str:
        """
        Demonstrates context awareness by changing its response based on the
        number of messages in the conversation.
        """
        num_messages = len(conversation.messages)
        user_message_count = sum(1 for msg in conversation.messages if msg.role == 'user')

        if num_messages == 1:
            # This is the first user message in a new conversation
            first_words = " ".join(conversation.messages[0].content.split()[:3])
            return f"Thank you for starting this conversation about '{first_words}'. How can I assist you further?"
        else:
            return f"(You have sent {user_message_count} messages in this chat). {next(self._placeholder_responses)}"