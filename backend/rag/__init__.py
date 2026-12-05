import json
from pathlib import Path

RAG_DIR = Path(__file__).resolve().parent
SUPPORTED_LANGUAGES = {"en", "si", "ta"}


def retrieve(reason_codes, lang):
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError("Language must be one of: en, si, ta.")

    notes = []
    notes_dir = RAG_DIR / "notes" / lang
    for path in sorted(notes_dir.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        codes_line = next((line for line in content.splitlines() if line.startswith("reason_codes:")), "")
        note_codes = set(codes_line.partition(":")[2].strip().split())
        if note_codes.intersection(reason_codes):
            notes.append({"file": path.name, "content": content})

    examples_path = RAG_DIR / "examples" / f"{lang}.json"
    examples = json.loads(examples_path.read_text(encoding="utf-8"))
    matching_examples = [
        example
        for example in examples
        if set(example.get("reason_codes", [])).intersection(reason_codes)
    ]
    return {"notes": notes, "examples": matching_examples}
