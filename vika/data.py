# vika/data.py
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Literal, Dict, Any, Optional
from pathlib import Path
from appdirs import user_data_dir

# --- CONFIGURATION ---
APP_NAME = "Vika"
APP_AUTHOR = "Vika-Chat" # Or your author name
DATA_DIR = Path(user_data_dir(APP_NAME, APP_AUTHOR))
CHAT_HISTORY_FILE = DATA_DIR / "vika_chats.json"


# --- DATA STRUCTURES ---
MessageRole = Literal["user", "assistant"]

@dataclass
class Message:
    # ... (code is identical to the original)
    role: MessageRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {"role": self.role, "content": self.content, "timestamp": self.timestamp.isoformat()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Message':
        return cls(role=data["role"], content=data["content"], timestamp=datetime.fromisoformat(data["timestamp"]))

@dataclass
class Conversation:
    # ... (code is identical to the original)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = "New Conversation"
    created_at: datetime = field(default_factory=datetime.now)
    messages: List[Message] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id, "title": self.title, "created_at": self.created_at.isoformat(),
            "messages": [msg.to_dict() for msg in self.messages]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Conversation':
        return cls(
            id=data["id"], title=data["title"], created_at=datetime.fromisoformat(data["created_at"]),
            messages=[Message.from_dict(msg_data) for msg_data in data["messages"]]
        )

class ChatManager:
    """Manages conversations and handles serialization to a user-specific data directory."""
    def __init__(self, filepath: Path):
        self.filepath = filepath
        self.conversations: List[Conversation] = []
        # Ensure the data directory exists
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        self.load_conversations()

    # ... (all other methods are identical to the original)
    def add_conversation(self, conversation: Conversation):
        self.conversations.insert(0, conversation)
        self.save_conversations()

    def get_conversation(self, convo_id: str) -> Optional[Conversation]:
        for convo in self.conversations:
            if convo.id == convo_id:
                return convo
        return None

    def get_recent_conversations(self, count: int) -> List[Conversation]:
        return self.conversations[:count]

    def delete_conversation(self, convo_id: str) -> bool:
        convo_to_delete = self.get_conversation(convo_id)
        if convo_to_delete:
            self.conversations.remove(convo_to_delete)
            self.save_conversations()
            return True
        return False

    def save_conversations(self):
        with open(self.filepath, 'w', encoding='utf-8') as f:
            json_data = [convo.to_dict() for convo in self.conversations]
            json.dump(json_data, f, indent=4, ensure_ascii=False)

    def load_conversations(self):
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                json_data = json.load(f)
            self.conversations = [Conversation.from_dict(data) for data in json_data]
        except (FileNotFoundError, json.JSONDecodeError):
            self.conversations = []