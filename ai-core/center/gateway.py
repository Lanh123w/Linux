import json, time, urllib.request, urllib.parse, ipaddress
from pathlib import Path

ROOT = Path.home() / ".local/share/nova-ai"
PRESETS = {
    "OpenAI": "https://api.openai.com/v1",
    "Gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "Claude": "https://api.anthropic.com/v1",
    "Groq": "https://api.groq.com/openai/v1",
    "DeepSeek": "https://api.deepseek.com/v1",
    "Mistral": "https://api.mistral.ai/v1",
    "OpenRouter": "https://openrouter.ai/api/v1",
    "Ollama": "http://127.0.0.1:11434/v1",
    "llama.cpp": "http://127.0.0.1:8080/v1",
    "vLLM": "http://127.0.0.1:8000/v1",
    "LM Studio": "http://127.0.0.1:1234/v1",
}


def local(url):
    p = urllib.parse.urlsplit(url)
    try:
        return ipaddress.ip_address(p.hostname).is_loopback
    except ValueError:
        return False


def validate(url):
    p = urllib.parse.urlsplit(url)
    if (
        not p.hostname
        or p.username
        or p.password
        or p.query
        or p.fragment
        or p.scheme not in (["https", "http"] if local(url) else ["https"])
    ):
        raise ValueError("Cần HTTPS hoặc địa chỉ loopback HTTP")


def secret(url, key=None):
    import gi

    gi.require_version("Secret", "1")
    from gi.repository import Secret

    schema = Secret.Schema.new(
        "os.nova.Provider",
        Secret.SchemaFlags.NONE,
        {"url": Secret.SchemaAttributeType.STRING},
    )
    attrs = {"url": url}
    if key is None:
        return Secret.password_lookup_sync(schema, attrs, None)
    if key == "":
        return Secret.password_clear_sync(schema, attrs, None)
    return Secret.password_store_sync(
        schema, attrs, Secret.COLLECTION_DEFAULT, "NOVA " + url, key, None
    )


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(url, model="", prompt=None, key=""):
    validate(url)
    claude = urllib.parse.urlsplit(url).hostname == "api.anthropic.com"
    headers = {"Content-Type": "application/json"}
    if claude:
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    elif key:
        headers["Authorization"] = "Bearer " + key
    endpoint = "/models"
    data = None
    if prompt is not None:
        endpoint = "/messages" if claude else "/chat/completions"
        data = json.dumps(
            dict(
                model=model,
                messages=[dict(role="user", content=prompt)],
                max_tokens=768,
            )
        ).encode()
    start = time.monotonic()
    req = urllib.request.Request(url + endpoint, data, headers)
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=45) as r:
        res = json.loads(r.read(4_000_000))
    if prompt is None:
        return [m["id"] for m in res["data"]]
    text = (
        res["content"][0]["text"] if claude else res["choices"][0]["message"]["content"]
    )
    return text, dict(
        seconds=round(time.monotonic() - start, 2), usage=res.get("usage")
    )


def routes(profiles, selected, mode, prompt):
    if mode == "Manual":
        return [selected]
    ordered = [selected] + [n for n in profiles if n != selected]
    cloud = mode == "Cloud First" or (mode == "Auto" and len(prompt) > 600)
    return sorted(
        ordered, key=lambda n: (n == "Offline" or local(profiles[n]["url"])) == cloud
    )


def offline(prompt, run):
    if not (ROOT / "qwen.gguf").exists():
        raise ValueError("Chưa tải model offline")
    text = (
        "<|im_start|>system\nAnswer concisely in the language of the user.<|im_end|>\n<|im_start|>user\n"
        + prompt
        + "<|im_end|>\n<|im_start|>assistant\n"
    )
    import tempfile, os

    with tempfile.NamedTemporaryFile(mode="w", dir=os.environ["XDG_RUNTIME_DIR"]) as f:
        f.write(text)
        f.flush()
        return run(
            [
                str(ROOT / "bin/llama-cli"),
                "-m",
                str(ROOT / "qwen.gguf"),
                "-f",
                f.name,
                "-no-cnv",
                "--no-display-prompt",
                "-n",
                "256",
                "-c",
                "2048",
                "-t",
                "3",
                "--temp",
                "0.2",
                "-r",
                "<|im_end|>",
            ],
            120,
        )
