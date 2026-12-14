"""Any OpenAI-compatible chat endpoint (Ollama, LM Studio, OpenRouter, ...) as judge only.

EVAL_JUDGE_URL (the base URL, without /chat/completions) and EVAL_JUDGE_API_KEY (optional) come from the
environment only. Neither may reach an error message, a log or a result file.
"""
import json
import os
import re
import urllib.error
import urllib.request

from .agy import JUDGE, verdict

DEFAULT_MODEL = ""  # no sensible default: --judge-model is required


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A followed redirect would send the key to another host."""
    def redirect_request(self, *args):
        return None


def check_model(model: str) -> str:
    if not model:
        raise ValueError("openai-compat needs --judge-model")
    return model


def check_ready() -> None:
    if not os.environ.get("EVAL_JUDGE_URL", "").startswith(("http://", "https://")):
        raise ValueError("openai-compat needs EVAL_JUDGE_URL set to an http or https base URL")


def judge(rubric: str, text: str, model: str, timeout: int = 300) -> bool:
    check_ready()
    body = json.dumps({"model": check_model(model), "temperature": 0,
                       "messages": [{"role": "user", "content": JUDGE.format(rubric=rubric, text=text)}]}).encode()
    headers = {"Content-Type": "application/json"}
    if key := os.environ.get("EVAL_JUDGE_API_KEY"):
        headers["Authorization"] = f"Bearer {key}"
    try:
        request = urllib.request.Request(os.environ["EVAL_JUDGE_URL"].rstrip("/") + "/chat/completions", body, headers)
        with urllib.request.build_opener(_NoRedirect).open(request, timeout=timeout) as response:
            answer = json.load(response)["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        note = " (rate limit)" if e.code == 429 else ""
        e.close()
        raise RuntimeError(f"openai-compat: HTTP {e.code}{note}") from None
    except Exception as e:  # the message of a URL or header error can hold the URL or the key
        raise RuntimeError(f"openai-compat: request failed ({type(e).__name__})") from None
    answer = re.sub(r"<think>.*?</think>", "", answer or "", flags=re.S)  # reasoning models
    passed = verdict(answer)
    if passed is None:
        raise RuntimeError(f"openai-compat: no PASS or FAIL: {answer[:80]!r}")
    return passed
