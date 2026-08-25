import asyncio
from typing import Optional, Dict, Any
import httpx
import json
import re
from app.config import settings
from app.services import llm_telemetry

try:
    import groq as _groq
    _GROQ_SDK_AVAILABLE = True
except Exception:
    _groq = None
    _GROQ_SDK_AVAILABLE = False


# Keyword fallback categories retained for deterministic fallback
KEYWORD_CATEGORIES = {
    'docs': ['docs', 'documentation', 'readme', 'guide', 'manual'],
    'video': ['youtube', 'vimeo', 'video'],
    'article': ['blog', 'article', 'post', 'medium'],
    'code': ['github', 'gitlab', 'npm', 'pypi', 'repository', 'repo'],
    'news': ['news', 'press', 'announc']
}


async def _call_groq(url: str, title: str, description: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if not getattr(settings, 'GROQ_API_KEY', None):
        return None

    # Improved prompt with explicit JSON schema and examples
    prompt = (
        "You are a web bookmark classifier. Given a URL, title, and optional description, "
        "return a single JSON object matching this schema:\n"
        "{\n  \"category\": \"code|docs|video|article|news|unknown\",\n  \"confidence\": 0.0-1.0,\n  \"tags\": [\"tag1\",\"tag2\"]\n}\n\n"
        "Allowed categories: code, docs, video, article, news, unknown. "
        "Choose the most specific category. Provide confidence as a float between 0 and 1.\n\n"
        "Example response:\n{\n  \"category\": \"code\",\n  \"confidence\": 0.92,\n  \"tags\": [\"github\", \"library\"]\n}\n\n"
        f"URL: {url}\n"
        f"Title: {title}\n"
        f"Description: {description or ''}\n\n"
        "Respond ONLY with the JSON object and no additional text."
    )

    # Try SDK first (if available)
    if _GROQ_SDK_AVAILABLE:
        try:
            # Defensive SDK usage: adapt to common SDK shapes
            if hasattr(_groq, 'Client'):
                client = _groq.Client(api_key=settings.GROQ_API_KEY, base_url=settings.GROQ_URL)
                # Try common completion invocation patterns
                if hasattr(client, 'completions') and hasattr(client.completions, 'create'):
                    resp = client.completions.create(model=settings.GROQ_MODEL, prompt=prompt, max_tokens=180, temperature=0.0)
                    # parse response
                    text = ''
                    if isinstance(resp, dict):
                        if 'choices' in resp and resp['choices']:
                            text = resp['choices'][0].get('text') or ''
                        else:
                            text = resp.get('text') or str(resp)
                    else:
                        text = str(resp)
                    m = re.search(r'\{.*\}', text, re.S)
                    if m:
                        parsed = json.loads(m.group(0))
                        llm_telemetry.record_success(settings.GROQ_MODEL, {'source': 'sdk'})
                        return parsed
            # Fallback SDK shapes: some SDKs expose a top-level 'completions' function
            if hasattr(_groq, 'completions') and hasattr(_groq.completions, 'create'):
                resp = _groq.completions.create(model=settings.GROQ_MODEL, prompt=prompt, max_tokens=180, temperature=0.0, api_key=settings.GROQ_API_KEY)
                text = ''
                if isinstance(resp, dict) and 'choices' in resp and resp['choices']:
                    text = resp['choices'][0].get('text') or ''
                else:
                    text = str(resp)
                m = re.search(r'\{.*\}', text, re.S)
                if m:
                    parsed = json.loads(m.group(0))
                    llm_telemetry.record_success(settings.GROQ_MODEL, {'source': 'sdk'})
                    return parsed
        except Exception:
            # fall through to HTTP path
            pass

    # HTTP fallback
    endpoint = f"{settings.GROQ_URL.rstrip('/')}" + f"/models/{settings.GROQ_MODEL}/completions"
    headers = {
        'Authorization': f"Bearer {settings.GROQ_API_KEY}",
        'Content-Type': 'application/json'
    }
    payload = {
        'prompt': prompt,
        'max_tokens': 180,
        'temperature': 0.0,
    }

    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT) as client:
            resp = await client.post(endpoint, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        # parse response similar to earlier logic
        text = ''
        if isinstance(data, dict):
            if 'choices' in data and isinstance(data['choices'], list) and data['choices']:
                first = data['choices'][0]
                text = first.get('text') or first.get('message') or ''
            else:
                text = data.get('text') or data.get('message') or json.dumps(data)
        else:
            text = str(data)

        m = re.search(r'\{.*\}', text, re.S)
        if m:
            try:
                parsed = json.loads(m.group(0))
                llm_telemetry.record_success(settings.GROQ_MODEL, {'source': 'http'})
                return parsed
            except Exception:
                pass

        lowered = text.lower()
        for cat in ['code', 'docs', 'video', 'article', 'news', 'unknown']:
            if cat in lowered:
                llm_telemetry.record_fallback(settings.GROQ_MODEL, 'partial_text_parse', {'text_snippet': lowered[:300]})
                return {'category': cat, 'confidence': 0.6, 'tags': []}
        llm_telemetry.record_fallback(settings.GROQ_MODEL, 'no_parse', {'response': text[:300]})
        return None
    except Exception as e:
        llm_telemetry.record_fallback(settings.GROQ_MODEL, 'http_error', {'error': str(e)})
        return None


def _deterministic_classify(url: str, title: str, description: Optional[str] = None) -> Dict[str, Any]:
    text = (title or '') + ' ' + (description or '') + ' ' + url
    text_lower = text.lower()

    if 'github.com' in url or 'gitlab.com' in url:
        return {'category': 'code', 'confidence': 0.98, 'tags': ['code']}

    for cat, kws in KEYWORD_CATEGORIES.items():
        for kw in kws:
            if kw in text_lower:
                return {'category': cat, 'confidence': 0.85, 'tags': [cat]}

    return {'category': 'unknown', 'confidence': 0.3, 'tags': []}


async def classify(url: str, title: str, description: Optional[str] = None) -> Dict[str, Any]:
    # Try LLM first
    llm_result = await _call_groq(url, title, description)
    if llm_result:
        # normalize keys
        category = llm_result.get('category') or llm_result.get('label')
        confidence = float(llm_result.get('confidence', 0.0)) if llm_result.get('confidence') is not None else 0.0
        tags = llm_result.get('tags') or llm_result.get('labels') or []
        if confidence >= settings.LLM_CONFIDENCE_THRESHOLD:
            return {'category': category or 'unknown', 'confidence': confidence, 'tags': tags}

    # fallback deterministic
    return _deterministic_classify(url, title, description)


def classify_sync(url: str, title: str, description: Optional[str] = None) -> Dict[str, Any]:
    return asyncio.get_event_loop().run_until_complete(classify(url, title, description))
