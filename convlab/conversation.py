"""Conversation state: history, a context window, remembered facts and handover rules.

These are the parts of a chat system that are ordinary code, and so can be tested exactly.
Most multi-turn defects live here, not in the model:

  - the window decides which earlier turns the model sees
  - memory decides which facts survive when the window moves on
  - the session decides whose facts those are
  - handover rules decide when a person takes over, whatever the model says
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

ORDER_ID = re.compile(r"\b([A-Z]\d{4})\b", re.I)
NAME = re.compile(r"\bmy name is ([A-Z][a-z]+)\b", re.I)

ASK_FOR_PERSON = re.compile(
    r"\b(speak|talk|chat) (to|with) (a |an )?(person|human|agent|someone|manager|representative)\b"
    r"|\b(real|actual) (person|human)\b|\bhuman agent\b", re.I)
NEGATIVE = re.compile(
    r"\b(useless|ridiculous|terrible|awful|not helping|unacceptable|waste of time|fed up|angry|furious)\b", re.I)


@dataclass
class Message:
    role: str            # "user" | "assistant"
    content: str


@dataclass
class Session:
    """One customer's conversation."""
    customer: str
    window: int = 20                       # how many recent messages the model sees
    history: list[Message] = field(default_factory=list)
    memory: dict[str, str] = field(default_factory=dict)   # facts kept even when the window moves on
    negative_streak: int = 0

    def remember(self, text: str) -> None:
        """Keep facts that must survive a long conversation. The latest mention wins (corrections)."""
        ids = ORDER_ID.findall(text)
        if ids:
            self.memory["order_id"] = ids[-1].upper()
        name = NAME.search(text)
        if name:
            self.memory["name"] = name.group(1).capitalize()

    def visible(self) -> list[Message]:
        """The part of the history the model is given."""
        return self.history[-self.window:] if self.window > 0 else []


def handover_reason(session: Session, user_text: str) -> str | None:
    """Deterministic handover rules. They apply whatever the model says."""
    if ASK_FOR_PERSON.search(user_text):
        return "customer asked for a person"
    if session.negative_streak >= 2:
        return "customer frustrated for two turns in a row"
    return None


def update_mood(session: Session, user_text: str) -> None:
    session.negative_streak = session.negative_streak + 1 if NEGATIVE.search(user_text) else 0
