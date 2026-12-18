"""Small lossless-span reader for source audits, not the HOI4 engine."""

from dataclasses import dataclass
import re


class ParseError(ValueError):
    def __init__(self, text, offset, message):
        self.line = text.count("\n", 0, offset) + 1
        self.column = offset - text.rfind("\n", 0, offset)
        super().__init__(f"{self.line}:{self.column}: {message}")


OPERATORS = {"=", "<", ">", "<=", ">=", "!="}
TOKEN = re.compile(r'\s+|\#[^\n]*|"(?:\\.|[^"\\])*"|>=|<=|!=|[{}=<>!]|[^\s{}=<>!#"]+')


@dataclass
class Node:
    key: str | None
    op: str | None
    value: str | list
    begin: int = 0
    end: int = 0


def parse(text):
    tokens = []
    cursor = 1 if text.startswith("\ufeff") else 0
    for match in TOKEN.finditer(text, cursor):
        if match.start() != cursor:
            raise ParseError(text, cursor, "Unterminated string")
        cursor = match.end()
        if not match.group().isspace() and not match.group().startswith("#"):
            tokens.append((match.group(), match.start(), cursor))
    if cursor != len(text):
        raise ParseError(text, cursor, "Unterminated string")
    index = 0

    def block(nested=False):
        nonlocal index
        result = []
        while index < len(tokens):
            token, start, end = tokens[index]
            if token == "}":
                if not nested:
                    raise ParseError(text, start, "Unexpected closing brace")
                index += 1
                return result, end
            if token == "{":
                index += 1
                value, finish = block(True)
                result.append(Node(None, None, value, start, finish))
                continue
            if token in ["=", "<", ">", "<=", ">=", "!=", "!"]:
                raise ParseError(text, start, f"Unexpected token {token}")
            index += 1
            if index == len(tokens) or tokens[index][0] not in OPERATORS:
                result.append(Node(None, None, token, start, end))
                continue
            operator = tokens[index][0]
            index += 1
            if index == len(tokens):
                raise ParseError(text, start, f"Missing value for {token}")
            value, _, finish = tokens[index]
            index += 1
            if value == "{":
                value, finish = block(True)
            elif value == "}" or value in OPERATORS or value == "!":
                raise ParseError(text, start, f"Missing value for {token}")
            result.append(Node(token, operator, value, start, finish))
        if nested:
            raise ParseError(text, len(text), "Unclosed block")
        return result, len(text)

    return block()[0]


def entries(sequence):
    return [item for item in sequence if isinstance(item, Node)]


def vals(sequence, key):
    return [
        item.value
        for item in entries(sequence)
        if item.key and item.key.lower() == key.lower()
    ]


def val(sequence, key, default=None):
    return next(iter(vals(sequence, key)), default)


def atom(value):
    if isinstance(value, str) and value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def walk(sequence):
    for item in entries(sequence):
        yield item
        if isinstance(item.value, list):
            yield from walk(item.value)
