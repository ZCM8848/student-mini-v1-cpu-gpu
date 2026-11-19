"""Character tokenizer and chat prompt format of student-mini-v1.

The training contract is ``prompt = [BOS, USER] + encode(question) + [ASSISTANT]``
and generation stops on EOS.  The mapping comes from the delivered
``native-nano/.../inputs.json`` (the same file the training producer wrote).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

BOS = 1
USER = 2
ASSISTANT = 3
EOS = 4
UNK = 5


@dataclass(frozen=True)
class Tokenizer:
    characters: dict[str, int]
    reverse: dict[int, str]
    special: dict[str, int]
    source_path: Path
    source_sha256: str

    @classmethod
    def load(cls, inputs_json: Path) -> "Tokenizer":
        inputs_json = Path(inputs_json).resolve()
        raw = inputs_json.read_bytes()
        payload = json.loads(raw.decode("utf-8"))
        tokenizer = payload.get("tokenizer")
        if not isinstance(tokenizer, dict):
            raise ValueError("inputs.json has no tokenizer")
        characters = {str(key): int(value) for key, value in tokenizer["characters"].items()}
        special = {str(key): int(value) for key, value in tokenizer["special"].items()}
        expected_special = {"PAD": 0, "BOS": BOS, "USER": USER, "ASSISTANT": ASSISTANT, "EOS": EOS, "UNK": UNK}
        if special != expected_special:
            raise ValueError(f"unexpected special tokens: {special}")
        reverse = {value: key for key, value in characters.items()}
        if len(reverse) != len(characters):
            raise ValueError("duplicate character ids")
        if tokenizer.get("vocab_capacity") != 256:
            raise ValueError("unexpected vocabulary capacity")
        return cls(
            characters=characters,
            reverse=reverse,
            special=special,
            source_path=inputs_json,
            source_sha256=hashlib.sha256(raw).hexdigest(),
        )

    def encode(self, text: str) -> list[int]:
        return [self.characters.get(character, UNK) for character in text]

    def decode(self, tokens: list[int], *, keep_eos: bool = False) -> str:
        parts: list[str] = []
        special_text = {
            0: "<PAD>",
            BOS: "<BOS>",
            USER: "<USER>",
            ASSISTANT: "<ASSISTANT>",
            EOS: "<EOS>",
            UNK: "[UNK]",
        }
        for token in tokens:
            if token == EOS and not keep_eos:
                break
            if token in self.reverse:
                parts.append(self.reverse[token])
            elif token in special_text:
                parts.append(special_text[token])
            else:
                parts.append("[UNK]")
        return "".join(parts)

    def prompt_tokens(self, question: str) -> list[int]:
        tokens = [BOS, USER] + self.encode(question) + [ASSISTANT]
        if len(tokens) + 12 > 32:
            raise ValueError("prompt exceeds the 32-token context budget")
        return tokens
