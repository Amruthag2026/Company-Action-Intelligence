"""Provider-agnostic LLM layer. Switch provider with LLM_PROVIDER in .env (gemini | openai | mock)."""
import json, re, logging
import httpx
from pydantic import ValidationError
from . import config

log = logging.getLogger("cai.llm")

class LLMError(Exception): ...
class LLMUnavailable(LLMError): ...   # no key configured -> callers use deterministic fallback

DEFAULT_MODELS = {"gemini": "gemini-3.1-flash-lite", "openai": "gpt-4o-mini"}

def _call(prompt: str, want_json: bool) -> str:
    p = config.LLM_PROVIDER
    if p == "mock" or not config.LLM_API_KEY:
        raise LLMUnavailable("No LLM configured")
    model = config.LLM_MODEL or DEFAULT_MODELS.get(p, "")
    try:
        if p == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            body = {"contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.2, **({"responseMimeType": "application/json"} if want_json else {})}}
            r = httpx.post(url, json=body, headers={"x-goog-api-key": config.LLM_API_KEY}, timeout=60)
            r.raise_for_status()
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        if p == "openai":
            body = {"model": model, "temperature": 0.2, "messages": [{"role": "user", "content": prompt}],
                    **({"response_format": {"type": "json_object"}} if want_json else {})}
            r = httpx.post("https://api.openai.com/v1/chat/completions", json=body,
                           headers={"Authorization": f"Bearer {config.LLM_API_KEY}"}, timeout=60)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
    except httpx.TimeoutException as e:
        raise LLMError("The AI service timed out") from e
    except httpx.HTTPStatusError as e:
        log.error("LLM HTTP %s: %s", e.response.status_code, e.response.text[:300])
        raise LLMError("Rate limited by the AI service" if e.response.status_code == 429 else "The AI service returned an error") from e
    except Exception as e:
        log.exception("LLM call failed"); raise LLMError("The AI service failed") from e
    raise LLMError(f"Unknown LLM_PROVIDER '{p}'")

def parse_json(raw: str) -> dict:
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    s, e = raw.find("{"), raw.rfind("}")
    if s < 0 or e < 0: raise ValueError("no JSON object found")
    return json.loads(raw[s:e + 1])

def generate_structured(prompt: str, model_cls):
    """Call LLM, validate against a Pydantic schema, retry once with the error fed back."""
    last = ""
    for attempt in range(2):
        raw = _call(prompt + (f"\n\nYour previous answer was invalid ({last}). Return ONLY valid JSON." if last else ""), True)
        try:
            return model_cls.model_validate(parse_json(raw))
        except (ValueError, ValidationError) as e:
            last = str(e)[:300]; log.warning("Invalid LLM JSON (attempt %s): %s", attempt + 1, last)
    raise LLMError("The AI returned an unreadable answer")

def generate_text(prompt: str) -> str:
    return _call(prompt, False).strip()

def load_prompt(name: str) -> str:
    return (config.PROMPTS_DIR / f"{name}.txt").read_text()
