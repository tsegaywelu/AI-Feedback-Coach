"""Offline provider for demos and tests. No API key, no network, same reply format."""

import json
import re
import time

_RUBRIC = re.compile(r"<rubric>\s*(.*?)\s*</rubric>", re.DOTALL)
_RESPONSE = re.compile(r"<student_response>\s*(.*?)\s*</student_response>", re.DOTALL)


class MockProvider:
    model_name = "mock"

    def __init__(self, delay_seconds: float = 0.0):
        self.delay_seconds = delay_seconds

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict:
        time.sleep(self.delay_seconds)
        rubric = json.loads(_RUBRIC.search(user_prompt).group(1))
        response = _RESPONSE.search(user_prompt).group(1)
        words = len(response.split())

        # Longer answers score higher. Simple, predictable, and clearly not a real grade.
        ratio = 0.8 if words >= 150 else 0.65 if words >= 80 else 0.5
        return {
            "criteria": [
                {
                    "name": c["name"],
                    "score": round(c["max_score"] * ratio),
                    "comment": f"(Mock) Your response addresses {c['name'].lower()}; add more specific detail.",
                }
                for c in rubric
            ],
            "strengths": [
                "(Mock) You answered the question directly.",
                f"(Mock) You wrote {words} words, which gives the reader context.",
            ],
            "next_steps": [
                "(Mock) Add one concrete example to support your main point.",
                "(Mock) End with a sentence that connects back to the question.",
            ],
            "summary": "(Mock) This is sample feedback from the offline mock provider, not a real AI grade.",
        }
