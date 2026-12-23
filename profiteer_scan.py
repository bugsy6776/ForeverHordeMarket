"""Read Forever Profiteer's own auction scan SavedVariables, without running game actions."""
import glob
import os
import re

_TOKEN = re.compile(
    r'''\s+|--\[(=*)\[.*?\]\1\]|--[^\r\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|-?(?:0[xX][0-9a-fA-F]+|(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?)|[A-Za-z_][A-Za-z_0-9]*|[{}\[\]=,;]''',
    re.S,
)


def find_saved_variables():
    """Return the newest account-wide Forever Profiteer SavedVariables file, if present."""
    roots = []
    for base in (os.environ.get("PROGRAMFILES(X86)"), os.environ.get("PROGRAMFILES")):
        if base:
            roots.append(os.path.join(base, "World of Warcraft", "_forever_", "WTF", "Account"))
    candidates = []
    for root in dict.fromkeys(roots):
        candidates.extend(glob.glob(os.path.join(root, "*", "SavedVariables", "ForeverProfiteer.lua")))
    candidates = [p for p in candidates if os.path.isfile(p)]
    return max(candidates, key=os.path.getmtime) if candidates else None


def _unquote(token):
    body = token[1:-1]
    out, i = [], 0
    simple = {"a": "\a", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v", "\\": "\\", '"': '"', "'": "'"}
    while i < len(body):
        if body[i] != "\\":
            out.append(body[i]); i += 1; continue
        i += 1
        if i >= len(body): break
        c = body[i]; i += 1
        if c in simple: out.append(simple[c])
        elif c == "z":
            while i < len(body) and body[i].isspace(): i += 1
        elif c == "x" and i + 2 <= len(body):
            out.append(chr(int(body[i:i + 2], 16))); i += 2
        elif c.isdigit():
            digits = c
            while i < len(body) and len(digits) < 3 and body[i].isdigit(): digits += body[i]; i += 1
            out.append(chr(int(digits) % 256))
        elif c == "\n": out.append("\n")
        else: out.append(c)
    return "".join(out)


class _Reader:
    def __init__(self, text):
        self.tokens = [m.group() for m in _TOKEN.finditer(text) if not m.group().isspace() and not m.group().startswith("--")]
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self):
        token = self.peek()
        if token is None: raise ValueError("Unexpected end of SavedVariables")
        self.i += 1
        return token

    def scalar(self):
        token = self.take()
        if token[:1] in ('"', "'"): return _unquote(token)
        if token == "true": return True
        if token == "false": return False
        if token == "nil": return None
        try:
            if token.lower().startswith("0x"): return int(token, 16)
            return float(token) if any(c in token for c in ".eE") else int(token)
        except ValueError:
            return token

    def value(self):
        if self.peek() != "{": return self.scalar()
        self.take(); result = {}; sequence = 1
        while self.peek() not in ("}", None):
            if self.peek() in (",", ";"):
                self.take(); continue
            if self.peek() == "[":
                self.take(); key = self.value()
                if self.take() != "]" or self.take() != "=": raise ValueError("Malformed keyed SavedVariable")
                value = self.value()
            elif (self.i + 1 < len(self.tokens)
                  and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", self.peek())
                  and self.tokens[self.i + 1] == "="):
                key = self.take(); self.take(); value = self.value()
            else:
                key = sequence; sequence += 1; value = self.value()
            if value is not None: result[key] = value
        if self.take() != "}": raise ValueError("Malformed SavedVariables table")
        return result


def read_saved_scan(path):
    """Return (item_id -> (unit_price_copper, quantity, timestamp), full_scan_time)."""
    with open(path, "r", encoding="utf-8", errors="replace") as stream:
        text = stream.read()
    match = re.search(r"(?m)^ForeverProfiteerDB\s*=\s*", text)
    if not match: raise ValueError("ForeverProfiteerDB was not found")
    db = _Reader(text[match.end():]).value()
    markets = db.get("realms", {}) if isinstance(db, dict) else {}
    # The desktop app is configured for the EU PvP Horde market. WoW Forever may
    # hide the realm name from addons, in which case Profiteer saves it as ?-Horde.
    choices = [(key, market) for key, market in markets.items()
               if isinstance(key, str) and key.lower().endswith("-horde") and isinstance(market, dict)]
    if not choices: return {}, 0
    key, market = max(choices, key=lambda pair: int(pair[1].get("lastScan", 0) or 0))
    prices = market.get("prices", {})
    result = {}
    if isinstance(prices, dict):
        for item_id, values in prices.items():
            if not isinstance(values, dict): continue
            try:
                iid = str(int(item_id)); price = int(values.get(1, 0) or 0)
                qty = int(values.get(2, 0) or 0); stamp = int(values.get(3, 0) or 0)
            except (TypeError, ValueError):
                continue
            result[iid] = (price, qty, stamp)
    return result, int(market.get("lastScan", 0) or 0)
