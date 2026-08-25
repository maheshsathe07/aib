from typing import Dict, List

RULES = [
    # simple rule examples
    { 'match': lambda b: 'github.com' in b.get('url', ''), 'tag': 'code' },
    { 'match': lambda b: b.get('classification', {}).get('category') == 'docs', 'tag': 'docs' },
    { 'match': lambda b: b.get('classification', {}).get('category') == 'video', 'tag': 'video' },
]


def apply_rules(bookmark: Dict) -> List[str]:
    """Apply lightweight fallback rules to produce tags for a bookmark."""
    tags = []
    for rule in RULES:
        try:
            if rule['match'](bookmark):
                tags.append(rule['tag'])
        except Exception:
            continue

    # de-dup
    return list(dict.fromkeys(tags))
