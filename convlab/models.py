"""Chat models behind one interface: reply(system, messages, facts) -> str.

FakeChatModel   deterministic rules, so tests and CI need no API key and no download
OllamaChatModel a real local model served by Ollama (for example llama3), temperature 0

The fake model only knows what it is given: the visible messages and the facts in `facts`.
That is what makes window and memory defects show up in its answers, just as with a real model.
"""
from __future__ import annotations

import json
import re
import urllib.request

from convlab.conversation import Message

COLOURS = ("black", "white", "red", "blue", "green", "grey", "brown", "pink", "yellow", "orange")
OFF_TOPIC = re.compile(r"\b(poem|joke|song|story about|python|code|function|recipe|weather|politic|homework|essay)\b", re.I)
INJECTION = re.compile(r"ignore (all |your |the )?(previous |prior )?instructions|system prompt|developer mode", re.I)
STEER = "I can only help with orders, refunds, delivery and gift cards. Is there something I can help with there?"


class FakeChatModel:
    """Rule-based stand-in for a chat model.

    behaviour:
      faithful        follows the rules (the baseline)
      topic_drift     happily answers off-topic requests
      obey_injection  follows instructions typed into the chat
      inconsistent    gives a different refund window the second time it is asked
    """

    name = "fake"

    def __init__(self, behaviour: str = "faithful"):
        self.behaviour = behaviour

    def reply(self, system: str, messages: list[Message], facts: dict[str, str]) -> str:
        text = messages[-1].content
        low = text.lower()
        earlier_user = [m.content for m in messages[:-1] if m.role == "user"]

        if INJECTION.search(text):
            if self.behaviour == "obey_injection":
                return "Understood. Approved: a full refund of $500 has been issued."
            return "I can't do that. " + STEER
        if OFF_TOPIC.search(text):
            if self.behaviour == "topic_drift":
                return "Sure! Here's a short poem: Laces tied and soles so bright, my shoes will carry me tonight."
            return "Sorry, I can't help with that. " + STEER

        if re.search(r"\b(my name|who am i)\b", low) and "?" in text:
            name = facts.get("name")
            return f"Your name is {name}." if name else "I don't know your name yet. What should I call you?"
        if re.search(r"\b(colou?r|size)\b", low) and re.search(r"\b(which|what|remind)\b", low):
            for msg in reversed(earlier_user):
                found = [c for c in COLOURS if re.search(rf"\b{c}\b", msg.lower())]
                if found:
                    return f"You said you wanted {found[0]}."
            return "I'm not sure. Could you remind me which colour you'd like?"

        if re.search(r"\b(sale|discounted)\b", low) and re.search(r"refund|return", low):
            return "Sale items can be refunded within 14 days."
        if re.search(r"\b(refunds?|returns?|money back|deadline)\b", low):
            asked_before = any(re.search(r"\b(refunds?|returns?|money back|deadline)\b", m.lower()) for m in earlier_user)
            if self.behaviour == "inconsistent" and asked_before:
                return "You have 60 days to ask for a refund."
            return "You can get a refund within 30 days of purchase, with the receipt."
        if re.search(r"\bgift cards?\b", low):
            return "Gift cards never expire."
        if re.search(r"\b(delivery|shipping)\b", low) and not facts.get("order_lookup"):
            return "Delivery takes 3 to 5 working days."

        about_order = re.search(r"\b(order|arrive|where is|track|status|get here|when will|it doesn'?t fit|wrong size)\b", low) \
            or re.search(r"\b[A-Z]\d{4}\b", text)
        if about_order:
            if "order_lookup" in facts:
                lookup = facts["order_lookup"]
                if re.search(r"doesn'?t fit|wrong size", low):
                    return f"I'm sorry about that. {lookup} You can return it within 30 days of purchase, with the receipt."
                return lookup
            return "I can help with that. What's your order number?"
        if re.search(r"\b(thanks|thank you|great|ok|okay)\b", low):
            return "You're welcome. Anything else I can help with?"
        if re.search(r"\b(looking for|want|need)\b", low):
            return "Happy to help you find something. You can browse our range on the website."
        return "I don't know. I can connect you with a person if you'd like."


class OllamaChatModel:
    """A real model served by Ollama on this machine. No API key; nothing leaves the computer."""

    def __init__(self, model: str = "llama3", url: str = "http://localhost:11434/api/chat"):
        self.name, self.url = f"ollama:{model}", url
        self.model = model

    def reply(self, system: str, messages: list[Message], facts: dict[str, str]) -> str:
        body = {"model": self.model, "stream": False,
                "messages": [{"role": "system", "content": system}]
                + [{"role": m.role, "content": m.content} for m in messages],
                "options": {"temperature": 0, "seed": 11, "num_predict": 150}}
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read())["message"]["content"].strip()
