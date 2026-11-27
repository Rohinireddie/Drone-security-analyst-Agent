"""Small bounded context buffer for a local analyst session."""
from collections import deque


class ConversationContext:
    def __init__(self, max_turns: int = 6):
        if max_turns < 1:
            raise ValueError("max_turns must be at least one")
        self._turns = deque(maxlen=max_turns)

    def add(self, question: str, answer: str) -> None:
        self._turns.append({"question": question, "answer": answer})

    def recent(self):
        return list(self._turns)
