import requests
from config import OLLAMA_GENERATE_URL, OLLAMA_TAGS_URL, DEFAULT_MODEL, REQUEST_TIMEOUT_SECONDS

PROMPTS = {
    "Professional": (
        "Rewrite the text in clear, natural, professional English. "
        "Correct grammar and improve flow. Preserve the original meaning and all facts. "
        "Return only the rewritten text."
    ),
    "Concise": (
        "Make the text shorter and clearer without losing important information. "
        "Preserve its meaning. Return only the revised text."
    ),
    "Technical": (
        "Improve the clarity and precision of this technical text. Preserve technical "
        "terms, identifiers, code, names, and factual meaning. Do not invent details. "
        "Return only the revised text."
    ),
    "Grammar": (
        "Correct spelling, grammar, punctuation, and sentence structure. Make the "
        "smallest changes necessary and preserve the meaning. Return only the corrected text."
    ),
    "Jira": (
        "Rewrite this as a clear, professional Jira comment or description. Keep all "
        "technical details and meaning. Use concise wording. Return only the revised text."
    ),
    "Casual": (
        "Rewrite this in natural, friendly everyday English. Keep the original meaning. "
        "Return only the revised text."
    ),
}

def get_models():
    response = requests.get(OLLAMA_TAGS_URL, timeout=5)
    response.raise_for_status()
    return [item["name"] for item in response.json().get("models", [])]

def optimize(text: str, mode: str = "Professional", model: str = DEFAULT_MODEL) -> str:
    text = (text or "").strip()
    if not text:
        raise ValueError("Please provide text to optimize.")

    response = requests.post(
        OLLAMA_GENERATE_URL,
        json={
            "model": model,
            "system": PROMPTS.get(mode, PROMPTS["Professional"]),
            "prompt": text,
            "stream": False,
            "options": {"temperature": 0.25},
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    result = response.json().get("response", "").strip()
    if not result:
        raise RuntimeError("The local model returned an empty response.")
    return result
