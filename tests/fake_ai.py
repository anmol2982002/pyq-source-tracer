"""A stand-in for the AI models: answers each step of the exam-answer pipeline from simple rules."""
from __future__ import annotations

import json
import re
from typing import Any, Callable, Optional


class FakeAI:
    """
    keep:   words a candidate passage or figure must contain to pass the relevance check
    write:  builds the draft from {"id": text} of the passages and figures the writer was shown
    """

    def __init__(self, parts: list[str], keep: list[str], write: Callable[[dict[str, str]], dict[str, Any]],
                 remove: Optional[list[str]] = None, quiz: Optional[dict[str, Any]] = None,
                 fail_models: tuple[str, ...] = ()) -> None:
        self.parts, self.keep, self.write = parts, keep, write
        self.remove, self.quiz, self.fail_models = remove or [], quiz, fail_models
        self.prompts: dict[str, list[str]] = {"plan": [], "select": [], "write": [], "check": [], "quiz": []}

    @staticmethod
    def blocks(prompt: str) -> dict[str, str]:
        """{"S1": text, "F1": text} listed in a prompt."""
        listed = prompt[max(prompt.rfind("CANDIDATE PASSAGES:"), prompt.rfind("\nPASSAGES:\n")) :]
        listed = listed.split("Return only JSON")[0]
        return {m.group(1): m.group(2) for m in re.finditer(r"^\[([SF]\d+)\](.*?)(?=^\[[SF]\d+\]|\Z)", listed, re.M | re.S)}

    def __call__(self, provider: str, model: str, prompt: str, settings: Any, max_tokens: int = 1800,
                 json_mode: bool = False) -> str:
        if model in self.fail_models:
            raise RuntimeError("503 UNAVAILABLE")
        if "You prepare textbook searches" in prompt:
            self.prompts["plan"].append(prompt)
            return json.dumps({"subject": "", "parts": [{"ask": p, "search": []} for p in self.parts]})
        if "Choose the textbook material" in prompt:
            self.prompts["select"].append(prompt)
            ok = [i for i, t in self.blocks(prompt).items() if any(k in t.lower() for k in self.keep)]
            return json.dumps({"parts": [{"part": 1, "passages": [i for i in ok if i[0] == "S"],
                                          "figures": [i for i in ok if i[0] == "F"]}]})
        if "writing a top-scoring answer" in prompt:
            self.prompts["write"].append(prompt)
            return json.dumps(self.write(self.blocks(prompt)))
        if "You are marking" in prompt:
            self.prompts["check"].append(prompt)
            return json.dumps({"remove": self.remove})
        if "board-exam MCQ writer" in prompt and self.quiz:
            self.prompts["quiz"].append(prompt)
            return json.dumps(self.quiz)
        return "{}"


def find(blocks: dict[str, str], word: str) -> str:
    return next(i for i, t in blocks.items() if word.lower() in t.lower())
