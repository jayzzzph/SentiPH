"""Remove personal details from review text before anyone else reads it."""
import re
from pathlib import Path

NAMES_FILE = Path("data/private_names.txt")  # names found in reviews; never committed

RULES = [
    (r"https?://\S+|www\.\S+", "[link]"),
    (r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[email]"),
    (r"(?<!\w)@\w{3,}", "[username]"),
    (r"\b(?i:ref(?:erence)?(?: ?(?:no|number|id))?)\.?\s*[:#]\s*[\w: -]*\d[\w:-]*", "REF: [number]"),
    # Phone, account, ticket and reference numbers: 7+ digits, spaces or dashes allowed.
    (r"\+?\d(?:[ -]?\d){6,}(?!\d)", "[number]"),
    (r"(?<![\w#])#?\d{5,}(?![\w%])", "[number]"),
    # Plate numbers such as ABC 1234.
    (r"\b[A-Z]{3}[ -]?\d{3,4}\b", "[plate]"),
]


def redact(text):
    text = str(text)
    for pattern, label in RULES:
        text = re.sub(pattern, label, text)
    if NAMES_FILE.exists():
        names = NAMES_FILE.read_text(encoding="utf-8").split()
        if names:
            text = re.sub(r"\b(?:" + "|".join(map(re.escape, names)) + r")\b", "[name]", text, flags=re.I)
    return re.sub(r"\[name\](?:\s+\[name\])+", "[name]", text)
