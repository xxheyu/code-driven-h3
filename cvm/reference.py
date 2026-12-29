"""GPT-Image-2 strict appearance, text-guided generation, or single-anchor editing."""
import base64
import io
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

from PIL import Image

from . import HD_SIZE, IMAGE_MODEL
from .pair import TYPES

ENDPOINT = "https://openrouter.ai/api/v1/images"
REFERENCE_SIZE = (1536, 864)


def resolve_backend(backend: str | None = None) -> str:
    backend = backend or os.environ.get("CVM_REFERENCE_BACKEND", "auto")
    if backend == "auto":
        if not any(os.environ.get(name, "").strip() for name in ("OPENAI_API_KEY", "OPENROUTER_API_KEY")):
            raise ValueError("Set OPENAI_API_KEY for the official API, or OPENROUTER_API_KEY for OpenRouter.")
        backend = "openai" if os.environ.get("OPENAI_API_KEY", "").strip() else "openrouter"
    if backend == "codex":
        from .codex import environment
        environment("chatgpt")
        return backend
    if backend not in ("openai", "openrouter"):
        raise ValueError("Reference backend must be auto, openai, openrouter or codex.")
    variable = "OPENAI_API_KEY" if backend == "openai" else "OPENROUTER_API_KEY"
    if not os.environ.get(variable, "").strip():
        raise ValueError(f"Set {variable} in the environment for the {backend} backend.")
    if backend == "openai":
        try:
            import openai  # noqa: F401
        except ImportError as exc:
            raise RuntimeError("Install the image API dependency: pip install -r requirements-openai.txt") from exc
    return backend


def request_openai(frame: Path, request_data: dict) -> dict:
    from openai import APIError, OpenAI

    key = os.environ["OPENAI_API_KEY"]
    try:
        # One paid edit; do not automatically repeat a timed-out image request.
        with OpenAI(api_key=key, base_url="https://api.openai.com/v1",
                    timeout=600.0, max_retries=0) as client, frame.open("rb") as source:
            result = client.images.edit(
                model=request_data["model"].removeprefix("openai/"),
                image=source, prompt=request_data["prompt"],
                size=request_data["size"], quality=request_data["quality"],
                n=1, output_format="png",
            )
        return result.model_dump(exclude_none=True)
    except APIError as exc:
        body = getattr(exc, "body", None)
        error = body.get("error", body) if isinstance(body, dict) else {}
        detail = error.get("message", type(exc).__name__) if isinstance(error, dict) else type(exc).__name__
        detail = str(detail).replace(key, "[REDACTED]")
        raise RuntimeError(f"OpenAI GPT-Image-2 request failed: {detail[:1000]}") from None


def payload(frame: Path, *, edit: str | None = None, pair_type: str | None = None,
            group_id: str = "pair", variant: str = "target",
            text_prompt: str | None = None, opening: str | None = None) -> dict:
    encoded = base64.b64encode(frame.read_bytes()).decode("ascii")
    if (edit is None) != (pair_type is None):
        raise ValueError("Supply both a pair type and the requested image edit.")
    if text_prompt is not None and (edit is not None or pair_type is not None):
        raise ValueError("Text-guided reference generation cannot be combined with Pair editing.")
    prompts = Path(__file__).resolve().parents[1] / "prompts"
    if opening is not None:
        if edit is not None or text_prompt is not None or not opening.strip():
            raise ValueError("Supply only the opening photograph description")
        prompt = ("Make one real live-action opening photograph from this Blender blocking frame. "
                  "Keep camera, framing, object counts, positions, any painted colors and depth ordering. "
                  "Replace simplified shapes with anatomically and physically credible subjects, "
                  "natural lighting, fine textures and contact shadows. No CGI, captions or labels. "
                  + opening)
    elif text_prompt is not None:
        if not text_prompt.strip():
            raise ValueError("The text prompt must not be empty.")
        prompt = (prompts / "reference_guided.txt").read_text().strip()
        prompt += "\n\nScene intent:\n" + text_prompt.strip()
    elif edit is None:
        prompt = (prompts / "reference.txt").read_text().strip()
    else:
        if pair_type not in TYPES or not edit.strip():
            raise ValueError("Pair editing requires a supported type and a non-empty edit.")
        template = json.loads((prompts / "reference_pair.json").read_text())
        prompt = (
            f"{template['instruction']} {template['rules'][pair_type]} "
            f"Group: {group_id}. Target variant: {variant}. Pair type: {pair_type}."
            " Retain the supplied anchor's existing photographic style, "
            "exposure, materials, and grade. Do not restyle it."
            " Correct the following previously observed visual failure while "
            "preserving every other reference-role and pair constraint: "
            f"{edit.strip()}"
        )
    with Image.open(frame) as image:
        if image.format not in ("PNG", "JPEG", "WEBP"):
            raise ValueError("Expected a PNG, JPEG or WebP reference.")
        mime = Image.MIME[image.format]
        size = image.size if pair_type is not None else REFERENCE_SIZE
        if opening is not None:
            size = HD_SIZE
    return {
        "model": IMAGE_MODEL,
        "prompt": prompt,
        "input_references": [{"type": "image_url", "image_url": {
            "url": f"data:{mime};base64,{encoded}"}}],
        "size": f"{size[0]}x{size[1]}",
        "quality": "medium",
        "n": 1,
        "provider": {"only": ["openai"], "allow_fallbacks": False},
    }


def generate(frame: Path, output: Path, *, edit: str | None = None,
             pair_type: str | None = None, group_id: str = "pair",
             variant: str = "target", text_prompt: str | None = None,
             backend: str | None = None, codex_size_policy: str | None = None,
             opening: str | None = None) -> None:
    if output.exists():
        raise FileExistsError(f"Refusing to repeat a paid edit over {output}")
    backend = resolve_backend(backend)
    request_data = payload(frame, edit=edit, pair_type=pair_type,
                           group_id=group_id, variant=variant, text_prompt=text_prompt, opening=opening)
    expected_size = tuple(int(value) for value in request_data["size"].split("x"))
    size_policy = "strict"
    if backend == "codex":
        size_policy = codex_size_policy or os.environ.get(
            "CVM_CODEX_IMAGE_SIZE_POLICY", "strict" if pair_type is not None else "native")
        if size_policy not in ("strict", "native"):
            raise ValueError("Codex image size policy must be strict or native.")
        from .codex_reference import request
        result = request(frame, request_data, output.expanduser().resolve(), size_policy=size_policy)
    elif backend == "openai":
        result = request_openai(frame, request_data)
    else:
        request = urllib.request.Request(
            ENDPOINT, data=json.dumps(request_data).encode(), method="POST",
            headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
                     "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                result = json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"GPT-Image-2 request failed: HTTP {error.code}") from error
    data = result.get("data")
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        raise ValueError("The image backend returned no image.")
    encoded = data[0].get("b64_json")
    if not isinstance(encoded, str) or not encoded:
        raise ValueError("GPT-Image-2 returned no base64 image.")
    raw = base64.b64decode(encoded, validate=True)
    with Image.open(io.BytesIO(raw)) as image:
        image.load()
        preserved = (f" Generated image preserved at {result['codex_task_dir']}/generated.png."
                     if backend == "codex" and "codex_task_dir" in result else "")
        if size_policy == "native":
            actual_ratio = image.width / image.height
            expected_ratio = expected_size[0] / expected_size[1]
            # A native 16:9 photograph differs from the 7:4 H3 canvas by 1.59%.
            tolerance = .02 if opening is not None else .01
            if min(image.size) < 256 or abs(actual_ratio / expected_ratio - 1) > tolerance:
                raise ValueError(f"Codex native image {image.size} must be at least 256 pixels on "
                                 f"the short edge and within {tolerance:.0%} of the requested aspect ratio. "
                                 "No resizing was applied." + preserved)
            if image.size != expected_size:
                print(f"[codex image] Preserving native size {image.width}x{image.height}; "
                      f"requested {expected_size[0]}x{expected_size[1]}. No resizing applied.", flush=True)
        elif image.size != expected_size:
            raise ValueError(
                f"Image backend returned {image.width}x{image.height}; "
                f"requested {expected_size[0]}x{expected_size[1]}. No resizing was applied." + preserved
            )
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as stream:
            image.convert("RGB").save(stream, format="PNG")
