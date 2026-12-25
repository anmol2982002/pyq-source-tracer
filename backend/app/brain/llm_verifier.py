from __future__ import annotations

import json
import re
import time
from typing import Any, Callable, Optional

import httpx

from app.config import UserSettings


def extract_json_block(text: str) -> Optional[dict[str, Any]]:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    # Strip optional thinking tags emitted by reasoning models
    text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        return None
    raw_obj = m.group(0)
    try:
        return json.loads(raw_obj)
    except Exception:
        # Recover cleanly from common trailing commas before } or ]
        repaired = re.sub(r",\s*([}\]])", r"\1", raw_obj)
        try:
            return json.loads(repaired)
        except Exception:
            return None


def _build_model_chain(settings: UserSettings) -> list[tuple[str, str]]:
    """
    Ordered backend model fallback chain prioritizing accuracy, context window, and reliability
    across the server-configured free-tier keys.
    """
    chain: list[tuple[str, str]] = []
    if settings.gemini_api_key:
        if settings.strong_models_only:
            # Google now answers "gemini-2.5-flash" with the smaller flash-lite, so the full Flash goes first
            return _dedupe_chain([("gemini", "gemini-3.5-flash"), ("gemini", settings.primary_model or "gemini-2.5-flash")])
        chain.append(("gemini", settings.primary_model or "gemini-2.5-flash"))
        chain.append(("gemini", "gemini-3.5-flash"))
        chain.append(("gemini", "gemma-4-31b-it"))
    if settings.groq_api_key:
        chain.append(("groq", "openai/gpt-oss-120b"))
        chain.append(("groq", "qwen/qwen3.8-27b"))
    return _dedupe_chain(chain)


def _build_light_chain(settings: UserSettings, small: bool = False) -> list[tuple[str, str]]:
    """
    Fast models for the small planning/checking steps, so the main model's quota goes to writing.
    In a bulk run the `small` prompts go to Groq first, because Gemini's daily limit is what holds the run up.
    """
    chain: list[tuple[str, str]] = []
    if settings.gemini_api_key:
        chain.append(("gemini", "gemini-3.5-flash-lite"))
    if settings.groq_api_key:
        chain.append(("groq", "openai/gpt-oss-120b"))
        chain.append(("groq", "qwen/qwen3.8-27b"))
    if small and settings.strong_models_only:
        chain.sort(key=lambda pm: pm[0] != "groq")
    return _dedupe_chain(chain + _build_model_chain(settings)[:2])


def _dedupe_chain(chain: list[tuple[str, str]]) -> list[tuple[str, str]]:
    seen: set[tuple[str, str]] = set()
    out: list[tuple[str, str]] = []
    for pair in chain:
        if pair not in seen:
            seen.add(pair)
            out.append(pair)
    return out


def is_llm_configured(settings: UserSettings) -> bool:
    return bool(settings.gemini_api_key or settings.groq_api_key)


def get_active_ai_summary(settings: UserSettings) -> dict[str, Any]:
    chain = _build_model_chain(settings)
    return {
        "enabled": bool(chain),
        "primary_provider": chain[0][0] if chain else "none",
        "primary_model": chain[0][1] if chain else "",
        "fallback_models": [f"{p}:{m}" for p, m in chain[1:]],
    }


def _error_text(resp: httpx.Response) -> str:
    """The provider's own message. Limit errors say which limit and how long to wait only at the end."""
    try:
        text = str(resp.json()["error"]["message"])
    except Exception:
        text = str(resp.text)
    text = re.sub(r"\s+", " ", re.sub(r"https?://\S+", "", text))
    return text if len(text) <= 420 else f"{text[:80]} ... {text[-330:]}"


def _invoke_single(
    provider: str,
    model: str,
    prompt: str,
    settings: UserSettings,
    max_tokens: int,
    json_mode: bool = False,
) -> Optional[str]:
    if provider == "gemini" and settings.gemini_api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        # Gemini counts hidden thinking tokens against this limit, so leave room for them;
        # without it long answers were cut off mid-JSON.
        headroom = 0 if "gemma" in model.lower() else 4096
        gen_cfg: dict[str, Any] = {"temperature": 0.2, "maxOutputTokens": max_tokens + headroom}
        headers = {"x-goog-api-key": settings.gemini_api_key}
        if json_mode and "gemma" not in model.lower():
            gen_cfg["responseMimeType"] = "application/json"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": gen_cfg,
        }
        with httpx.Client(timeout=65.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            if resp.status_code == 400 and json_mode and "responseMimeType" in gen_cfg:
                gen_cfg.pop("responseMimeType", None)
                resp = client.post(url, headers=headers, json=payload)
        if resp.status_code >= 400:
            raise RuntimeError(f"Gemini {model} HTTP {resp.status_code}: {_error_text(resp)}")
        data = resp.json()
        candidates = data.get("candidates") or []
        if not candidates:
            return None
        if json_mode and candidates[0].get("finishReason") == "MAX_TOKENS":
            raise RuntimeError(f"Gemini {model} reply was cut off at the token limit")
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        return "".join(str(p.get("text") or "") for p in parts if not p.get("thought")).strip() or None

    if provider == "groq" and settings.groq_api_key:
        body: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        with httpx.Client(timeout=65.0) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.groq_api_key}",
                    "Content-Type": "application/json",
                },
                json=body,
            )
            if resp.status_code == 400 and json_mode and "response_format" in body:
                body.pop("response_format", None)
                resp = client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.groq_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=body,
                )
        if resp.status_code >= 400:
            raise RuntimeError(f"Groq {model} HTTP {resp.status_code}: {resp.text[:220]}")
        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            return None
        return str((choices[0].get("message") or {}).get("content") or "").strip() or None

    return None


def call_llm_with_meta(
    prompt: str,
    settings: UserSettings,
    max_tokens: int = 1800,
    json_mode: bool = False,
) -> tuple[Optional[str], str, str]:
    """Calls configured backend AI chain with automatic fallback on 503/429/errors."""
    last_err: Optional[Exception] = None
    for provider, model in _build_model_chain(settings):
        try:
            if json_mode:
                try:
                    text = _invoke_single(
                        provider,
                        model,
                        prompt,
                        settings,
                        max_tokens=max_tokens,
                        json_mode=True,
                    )
                except TypeError:
                    text = _invoke_single(provider, model, prompt, settings, max_tokens=max_tokens)
            else:
                text = _invoke_single(provider, model, prompt, settings, max_tokens=max_tokens)
            if text and text.strip():
                return text.strip(), provider, model
        except Exception as exc:
            last_err = exc
            continue
    if last_err is not None:
        raise RuntimeError(f"All configured backend AI models failed: {last_err}")
    return None, "none", ""


def _minute_limit_wait(error: str) -> Optional[float]:
    """Seconds until a per-minute limit clears, or None if waiting would not help (e.g. a daily limit)."""
    if " 429" not in error or re.search(r"per.?day", error, re.IGNORECASE):
        return None
    m = re.search(r"(?:retry|try again) in ([\d.]+)\s*s", error, re.IGNORECASE)
    return float(m.group(1)) + 1 if m and float(m.group(1)) <= 65 else None


def call_llm_json(
    prompt: str,
    settings: UserSettings,
    max_tokens: int = 1800,
    validate: Optional[Callable[[dict[str, Any]], Optional[str]]] = None,
    light: bool = False,
    small: bool = False,
) -> tuple[dict[str, Any], str, str]:
    """
    Calls the model chain until one returns usable JSON. `validate` returns a reason to reject a reply
    (the next model is then tried) or None to accept it. Raises RuntimeError if no model succeeds.
    """
    chain = _build_light_chain(settings, small) if light else _build_model_chain(settings)
    last_err = "no AI model is configured"
    for provider, model in chain:
        for attempt in range(4):
            try:
                try:
                    raw = _invoke_single(provider, model, prompt, settings, max_tokens=max_tokens, json_mode=True)
                except TypeError:
                    raw = _invoke_single(provider, model, prompt, settings, max_tokens=max_tokens)
            except Exception as exc:
                last_err = str(exc)
                pause = _minute_limit_wait(last_err) if settings.strong_models_only else None
                if pause and attempt < 3:
                    time.sleep(pause)
                    continue
                if attempt == 0 and not light and " 503" in last_err:
                    time.sleep(1.5)  # brief overload spike: one more try before a weaker model
                    continue
                break
            parsed = extract_json_block(raw or "")
            if not isinstance(parsed, dict):
                last_err = f"{model} did not return valid JSON"
                break
            problem = validate(parsed) if validate else None
            if problem:
                last_err = f"{model}: {problem}"
                break
            return parsed, provider, model
    raise RuntimeError(f"All configured backend AI models failed: {last_err}")


def call_llm(prompt: str, settings: UserSettings, max_tokens: int = 1800) -> Optional[str]:
    text, _p, _m = call_llm_with_meta(prompt, settings, max_tokens=max_tokens)
    return text


def generate_hyde_textbook_query(question_text: str, settings: UserSettings, force: bool = False) -> Optional[str]:
    if not is_llm_configured(settings):
        return None
    if not force and not settings.enable_llm_verifier:
        return None
    prompt = (
        "You are a medical/academic textbook search assistant. Rewrite the core concept tested by this exam question "
        "into 2 concise textbook sentences AND list 5 alternative textbook terms/chapter synonyms (e.g. if question says "
        "'kerosene poisoning', include 'hydrocarbons petroleum distillates chemical pneumonitis'; if 'rapid tranquilization', "
        "include 'acute agitation chemical restraint haloperidol lorazepam').\n"
        "Return plain text only (no markdown, no question marks).\n\n"
        f"Question:\n{question_text}"
    )
    try:
        out = call_llm(prompt, settings, max_tokens=260)
        return out.strip() if out and len(out.strip()) > 15 else None
    except Exception:
        return None


def verify_and_explain_candidates(
    question: dict[str, Any],
    candidates: list[dict[str, Any]],
    settings: UserSettings,
    force: bool = False,
) -> Optional[dict[str, Any]]:
    """
    Grounded LLM verifier: inspects top candidate parent passages and produces
    verified match ranking, exact verbatim quotes, match_type, and plain-English explanation.
    """
    if not is_llm_configured(settings) or not candidates:
        return None
    if not force and not settings.enable_llm_verifier:
        return None

    cand_blocks = []
    for c in candidates[:8]:
        ctx = c.get("parent_content") or c.get("content") or ""
        cand_blocks.append(
            f"[CANDIDATE id={c['id']} book=\"{c['book_title']}\" book_page={c.get('printed_page') or c['pdf_page']} "
            f"pdf_page={c['pdf_page']} breadcrumb=\"{c['breadcrumb']}\"]\n{ctx[:1600]}"
        )

    prompt = (
        "You are a strict academic source attribution verifier. Given an exam question (which may be paraphrased or use "
        "clinical synonyms) and candidate passages extracted from reference books, determine WHICH candidate passage actually "
        "contains the source material for the question. ONLY cite provided candidates.\n"
        "If NONE of the candidates genuinely cover the question's facts/concepts, set found=false.\n\n"
        f"QUESTION:\n{question.get('raw_text') or question.get('stem')}\n\n"
        "CANDIDATES:\n" + "\n\n---\n\n".join(cand_blocks) + "\n\n"
        "Respond strictly with valid JSON matching:\n"
        "{\n"
        '  "found": true,\n'
        '  "primary_chunk_id": 123,\n'
        '  "match_type": "direct_verbatim | paraphrased | conceptual | multi_part | visual_table",\n'
        '  "confidence": 0.90,\n'
        '  "verbatim_quote": "exact contiguous quote copied verbatim from the chosen candidate",\n'
        '  "explanation": "Clear 1-2 sentence explanation for the student explaining where and how the book covers this."\n'
        "}"
    )
    try:
        raw = call_llm(prompt, settings, max_tokens=700)
        if not raw:
            return None
        return extract_json_block(raw)
    except Exception:
        return None
