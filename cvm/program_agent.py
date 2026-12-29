"""Launch the coding agent used by the procedural video stage."""
import os
from pathlib import Path
import shutil

from . import PROGRAM_MODEL


def agent_command(output: Path, *, backend: str | None = None,
                  model: str | None = None, codex_auth: str | None = None) -> tuple[list[str], dict[str, str]]:
    """Validate prerequisites before creating a workspace; never persist keys."""
    backend = backend or os.environ.get("CVM_PROGRAM_BACKEND", "copilot")
    model = model or os.environ.get("CVM_PROGRAM_MODEL") or PROGRAM_MODEL
    if backend not in ("copilot", "codex"):
        raise ValueError("Program backend must be 'copilot' or 'codex'.")
    env = os.environ.copy()
    if shutil.which(backend) is None:
        raise FileNotFoundError(f"{backend} CLI is not on PATH. Activate the configured "
                                f"environment and install the {backend} CLI first.")
    prompt = (
        f"Read {output / 'AGENTS.md'} and {output / 'TASK.md'}. "
        "Complete only this isolated prompt-to-Three.js task autonomously. "
        "No reference video exists. Build, render, directly inspect generated "
        "keyframes/contact sheets against the prompt, refine, and deliver the "
        "fresh Candidate without waiting for user feedback."
    )
    if backend == "copilot":
        return [
            "copilot", "-C", str(output), "--model", model,
            "--agent", "video-prompt-threejs",
            "--reasoning-effort", "xhigh", "--allow-all-tools", "--no-ask-user",
            "--no-remote", "--no-remote-export", "--autopilot", "--prompt",
            prompt + " Complete this as one uninterrupted /goal session.",
        ], env
    from .codex import command
    args, env = command(output, auth=codex_auth, model=model)
    return args + [prompt], env
