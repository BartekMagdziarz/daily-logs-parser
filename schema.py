# schema.py
INCIDENT_SCHEMA = {
    "name": "daily_incident_report",
    "strict": True,  # enforce schema adherence
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "day_label": {"type": "string", "description": "E.g., 'DZIEŃ 20' or a date if available"},
            "incidents": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "equipment_id": {"type": "string"},
                        "equipment_type": {"type": "string"},
                        "failure_mode": {"type": "string"},
                        "is_root_cause": {"type": "boolean"},
                        "start_time": {"type": "string", "description": "HH:MM if present"},
                        "end_time": {"type": "string"},
                        "duration_minutes": {"type": "integer"},
                        "plant_impact": {"type": "string"},
                        "actions_taken": {"type": "string"},
                        "status": {"type": "string", "description": "e.g., fixed/workaround/pending"},
                        "confidence": {"type": "number"},
                        "source_spans": {
                            "type": "array",
                            "items": {"type": "string"}
                        }
                    },
                    "required": ["equipment_id", "equipment_type", "failure_mode", "is_root_cause", "start_time", "end_time", "duration_minutes", "plant_impact", "actions_taken", "status", "confidence", "source_spans"]
                }
            }
        },
        "required": ["day_label", "incidents"]
    }
}
