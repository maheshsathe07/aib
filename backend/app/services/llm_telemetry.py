import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

_base = Path(__file__).resolve().parents[2] / '.telemetry'
_base.mkdir(parents=True, exist_ok=True)
_logfile = _base / 'llm_events.log'


def _append(event: Dict[str, Any]):
    event['ts'] = datetime.utcnow().isoformat() + 'Z'
    with _logfile.open('a', encoding='utf-8') as f:
        f.write(json.dumps(event, default=str) + '\n')


def record_success(model: str, details: Dict[str, Any]):
    _append({'type': 'llm_success', 'model': model, 'details': details})


def record_fallback(model: str, reason: str, details: Dict[str, Any] = None):
    _append({'type': 'llm_fallback', 'model': model, 'reason': reason, 'details': details or {}})
