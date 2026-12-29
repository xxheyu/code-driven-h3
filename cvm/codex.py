"""Explicit subscription/API authentication for local Codex jobs."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from . import PROGRAM_MODEL

LOGIN_HELP = ("Run `codex login --device-auth` in the activated environment, sign in with "
              "your ChatGPT account, then verify with `codex login status`. "
              "Use the same OS user and CODEX_HOME for login and generation.")


def environment(auth=None):
    auth = auth or os.environ.get("CVM_CODEX_AUTH", "chatgpt")
    if auth not in ("chatgpt", "api"):
        raise ValueError("CVM_CODEX_AUTH / --codex-auth must be chatgpt or api.")
    if shutil.which("codex") is None:
        raise FileNotFoundError("Install the Codex CLI and make sure it is on PATH.")
    env = os.environ.copy()
    if auth == "api":
        key = env.get("OPENAI_API_KEY") or env.get("CODEX_API_KEY")
        if not key or not key.strip():
            raise ValueError("Set OPENAI_API_KEY before using Codex with API authentication.")
        env["CODEX_API_KEY"] = key
        env["OPENAI_BASE_URL"] = "https://api.openai.com/v1"
        env.pop("CODEX_ACCESS_TOKEN", None)
    else:
        # Do not let a shell-level key or provider override turn a subscription
        # job into API usage. Keep saved credentials under the user's own home.
        for name in list(env):
            if (name.endswith("API_KEY") or name in {
                "CODEX_ACCESS_TOKEN", "OPENAI_BASE_URL", "OPENAI_ORG_ID",
                "OPENAI_ORGANIZATION", "OPENAI_PROJECT_ID", "OPENAI_PROJECT",
                "CHATGPT_BASE_URL",
            }):
                env.pop(name, None)
        status = subprocess.run(["codex", "login", "status"], env=env,
                                capture_output=True, text=True, timeout=30)
        message = (status.stdout + status.stderr).lower()
        # Fail closed: never fall back to a stored API key, and don't force a
        # new login mode until the existing credential has been checked.
        if status.returncode != 0 or not any(text in message for text in (
                "logged in using chatgpt", "logged in with chatgpt")):
            raise ValueError("A saved ChatGPT login is required for subscription usage. " + LOGIN_HELP)
    return auth, env


def command(output: Path, *, auth=None, model=None):
    auth, env = environment(auth)
    args = [
        "codex", "exec", "--ignore-user-config", "--ephemeral",
        "--skip-git-repo-check", "--cd", str(output),
        "--model", model or os.environ.get("CVM_PROGRAM_MODEL") or PROGRAM_MODEL,
        "--sandbox", "workspace-write",
        "-c", 'approval_policy="never"',
        "-c", 'model_provider="openai"',
        "-c", f'forced_login_method="{auth}"',
        "-c", 'model_reasoning_effort="xhigh"',
        "-c", 'model_reasoning_summary="none"',
        "-c", "sandbox_workspace_write.network_access=true",
    ]
    if auth == "api":
        args += ["-c", 'openai_base_url="https://api.openai.com/v1"']
    return args, env


def ask(folder, prompt, image=None, *, rules="Return just the requested Python declarations. No tools, imports or Markdown."):
    args, env = command(folder)
    args[args.index("--sandbox") + 1] = "read-only"
    if image is not None:
        args += ["--image", str(image)]
    with TemporaryDirectory(dir=folder) as tmp:
        reply = Path(tmp) / "reply.txt"
        subprocess.run(
            [*args, "--output-last-message", str(reply), "--", "-"],
            input=rules + "\n" + prompt,
            text=True,
            env=env,
            check=True,
            timeout=900,
        )
        return reply.read_text().strip()
