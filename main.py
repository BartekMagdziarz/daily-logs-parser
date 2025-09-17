import os, re, json, sys, csv
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError
from rapidfuzz import process
from typing import List, Dict, Any
import pandas as pd

from openai import OpenAI
from schema import INCIDENT_SCHEMA

load_dotenv()
MODEL = os.getenv("OPENAI_MODEL")
client = OpenAI()

NOISE_PATTERNS = [
    r"^Przepływ solanki.*",
    r"^Zapas operacyjny solanki.*",
    r"^Stany wody amoniakalnej.*",
    r"^Chlorek wapnia.*",
    r"^Hopkalit.*",
    r"^Produkcja zgodnie z planem.*",
    r"^W ruchu jeden aparat III°.*",
    r"^Stacja wyparna.*",
    r"^\s*$"
]
NOISE_RE = re.compile("|".join(f"(?:{p})" for p in NOISE_PATTERNS), re.IGNORECASE)

DAY_SPLIT_RE = re.compile(r"(DZIEŃ\s+\d+)", re.IGNORECASE)

def split_by_day(text: str) -> List[Dict[str, str]]:
    parts = DAY_SPLIT_RE.split(text)
    # parts like ["", "DZIEŃ 20", " ...content...", "DZIEŃ 21", " ...", ...]
    chunks = []
    for i in range(1, len(parts), 2):
        day_label = parts[i].strip()
        content = parts[i+1] if i+1 < len(parts) else ""
        chunks.append({"day_label": day_label, "content": content.strip()})
    return chunks

def clean_text(block: str) -> str:
    lines = []
    for ln in block.splitlines():
        if not NOISE_RE.match(ln.strip()):
            lines.append(ln)
    text = "\n".join(lines).strip()
    # Small dedupe of exact consecutive lines
    deduped = []
    last = None
    for ln in text.splitlines():
        if ln.strip() != last:
            deduped.append(ln)
            last = ln.strip()
    return "\n".join(deduped).strip()

SYSTEM_PROMPT = """Jesteś asystentem do ekstrakcji incydentów technicznych z dziennych raportów zakładu.
Zwracaj WYŁĄCZNIE JSON zgodny z dostarczonym schematem.
Zasady:
- Wylistuj tylko zdarzenia awarii/usterek/awaryjnych postojów oraz istotnych prac naprawczych.
- Jeśli widzisz łańcuch przyczyn i skutków, oznacz root cause jako is_root_cause=true, a skutki jako false.
- Czasy pobieraj z fragmentów typu 'O HH:MM', 'Od HH:MM do HH:MM', '… przez X godzin/minut'.
- Jeśli da się policzyć duration_minutes, zrób to. Gdy niepewne, oszacuj ostrożnie i obniż confidence.
- Uzupełnij equipment_type, jeśli wynika z tekstu (np. kalcynator, przenośnik, EC/K-1 itp.).
- plant_impact opisz krótko (np. 'wyłączenie 2 ciągów', 'ograniczenie do 1 kalcynatora').
- actions_taken: najważniejsze czynności (wymiana, spawanie, regulacja, obejście).
- status: fixed / workaround / pending / planned.
- Do source_spans umieść krótkie cytaty wspierające ustalenia.
"""

USER_TEMPLATE = """{day_label}
---
{clean_block}
"""

def extract_incidents(day_label: str, clean_block: str) -> Dict[str, Any]:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.format(day_label=day_label, clean_block=clean_block)}
        ],
        response_format={
            "type": "json_schema",
            "json_schema": INCIDENT_SCHEMA
        },
        temperature=1.0,
    )
    content = response.choices[0].message.content
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Fallback: sometimes models wrap code fences—strip them
        content2 = content.strip().removeprefix("```json").removesuffix("```").strip()
        return json.loads(content2)

def main(infile: str):
    raw = Path(infile).read_text(encoding="utf-8")
    days = split_by_day(raw)
    outdir = Path("out"); outdir.mkdir(exist_ok=True)

    jsonl_path = outdir / "incidents.jsonl"
    csv_path = outdir / "incidents_flat.csv"
    all_rows = []

    with jsonl_path.open("w", encoding="utf-8") as fw:
        for d in days:
            day_label = d["day_label"]
            clean_block = clean_text(d["content"])
            if not clean_block:
                continue
            result = extract_incidents(day_label, clean_block)
            # write JSONL per day
            fw.write(json.dumps(result, ensure_ascii=False) + "\n")

            # flatten for CSV
            for inc in result.get("incidents", []):
                row = {
                    "day_label": result.get("day_label", day_label),
                    "equipment_id": inc.get("equipment_id"),
                    "equipment_type": inc.get("equipment_type"),
                    "area_or_line": inc.get("area_or_line"),
                    "failure_mode": inc.get("failure_mode"),
                    "is_root_cause": inc.get("is_root_cause"),
                    "start_time": inc.get("start_time"),
                    "end_time": inc.get("end_time"),
                    "duration_minutes": inc.get("duration_minutes"),
                    "plant_impact": inc.get("plant_impact"),
                    "actions_taken": inc.get("actions_taken"),
                    "status": inc.get("status"),
                    "confidence": inc.get("confidence"),
                }
                all_rows.append(row)

    pd.DataFrame(all_rows).to_csv(csv_path, index=False, encoding="utf-8")
    print(f"✅ Done. JSONL: {jsonl_path}  CSV: {csv_path}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py data/sample_report.txt")
        sys.exit(1)
    main(sys.argv[1])
