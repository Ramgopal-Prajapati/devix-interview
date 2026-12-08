import json
import os
import re
import time
import base64
import requests
from .models import PlatformSetting


DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
FALLBACK_GEMINI_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
DEPRECATED_MODEL_PREFIXES = ("gemini-1.0", "gemini-1.5", "gemini-2.0", "gemini-2.5")


def normalize_gemini_model(model_name):
    """Ensures deprecated model names automatically map to current supported Gemini models."""
    name = (model_name or "").strip()
    if not name or any(name.startswith(pref) for pref in DEPRECATED_MODEL_PREFIXES):
        return DEFAULT_GEMINI_MODEL
    return name


def get_gemini_api_key(user=None):
    """
    Resolves Gemini Free API key cleanly from:
    1. User's personal saved key (if user provided one in profile/setup)
    2. Environment variable GEMINI_API_KEY
    3. PlatformSetting GEMINI_API_KEY in admin settings
    """
    if user and getattr(user, "is_authenticated", False):
        profile = getattr(user, "profile", None)
        if profile and getattr(profile, "gemini_api_key", ""):
            k = profile.gemini_api_key.strip()
            if is_valid_gemini_key(k):
                return k

    env_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if is_valid_gemini_key(env_key):
        return env_key

    db_key = (PlatformSetting.get_setting("GEMINI_API_KEY", "") or "").strip()
    if is_valid_gemini_key(db_key):
        return db_key

    return ""


def is_valid_gemini_key(key):
    return bool(
        key
        and len(key) > 15
        and "your-google-gemini-api-key" not in key.lower()
        and "placeholder" not in key.lower()
    )


def get_active_gemini_model():
    raw = os.getenv("GEMINI_MODEL") or PlatformSetting.get_setting("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    return normalize_gemini_model(raw)


def _strip_json_fences(raw_text):
    cleaned = (raw_text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    return cleaned


def call_gemini_json(prompt, user=None, temperature=0.35, max_output_tokens=2048, timeout=20, file_bytes=None, file_mime_type=None):
    """
    Calls Google Gemini Free API and returns parsed JSON + metadata (model_used, latency_ms).
    Supports both official `google-genai` SDK (when installed) and direct Gemini Developer REST API.
    """
    api_key = get_gemini_api_key(user=user)
    if not api_key:
        raise ValueError("Gemini API key is not configured.")

    preferred_model = get_active_gemini_model()
    models_to_try = [preferred_model] + [m for m in FALLBACK_GEMINI_MODELS if m != preferred_model]

    last_error = None

    # Path 1: Official google-genai Python SDK (if installed)
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        contents = prompt
        if file_bytes and file_mime_type:
            contents = [
                types.Part.from_bytes(data=file_bytes, mime_type=file_mime_type),
                prompt,
            ]

        for model_name in models_to_try:
            try:
                start_t = time.time()
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=temperature,
                        max_output_tokens=max_output_tokens,
                        response_mime_type="application/json",
                    ),
                )
                latency_ms = int((time.time() - start_t) * 1000)
                raw_text = response.text or ""
                parsed = json.loads(_strip_json_fences(raw_text))
                return parsed, model_name, latency_ms
            except Exception as sdk_err:
                last_error = sdk_err
                continue
    except ImportError:
        pass

    # Path 2: Official Gemini Developer REST API (zero external dependency fallback)
    parts = []
    if file_bytes and file_mime_type:
        parts.append({
            "inline_data": {
                "mime_type": file_mime_type,
                "data": base64.b64encode(file_bytes).decode("ascii"),
            }
        })
    parts.append({"text": prompt})

    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
            "responseMimeType": "application/json",
        },
    }

    for model_name in models_to_try:
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        try:
            start_t = time.time()
            res = requests.post(endpoint, json=payload, timeout=timeout)
            latency_ms = int((time.time() - start_t) * 1000)
            if res.status_code == 200:
                data = res.json()
                raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(_strip_json_fences(raw_text))
                return parsed, model_name, latency_ms
            last_error = RuntimeError(f"Gemini API HTTP {res.status_code}: {res.text[:300]}")
        except Exception as rest_err:
            last_error = rest_err
            continue

    raise RuntimeError(f"All Gemini models failed: {last_error}")


def test_gemini_connection(api_key, model_name=None):
    """Tests whether a Gemini Free API key works and returns status + message."""
    if not is_valid_gemini_key(api_key):
        return False, "Please enter a valid Google Gemini API key."

    model = normalize_gemini_model(model_name or get_active_gemini_model())
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key.strip()}"
    payload = {
        "contents": [{"parts": [{"text": 'Return JSON: {"ok": true, "greeting": "Gemini Connected"}'}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 60, "responseMimeType": "application/json"},
    }
    try:
        res = requests.post(endpoint, json=payload, timeout=10)
        if res.status_code == 200:
            return True, f"Connected successfully using {model}!"
        err_msg = res.text[:200]
        try:
            err_json = res.json()
            err_msg = err_json.get("error", {}).get("message", err_msg)
        except Exception:
            pass
        return False, f"Gemini returned status {res.status_code}: {err_msg}"
    except Exception as e:
        return False, f"Network error connecting to Gemini API: {e}"
