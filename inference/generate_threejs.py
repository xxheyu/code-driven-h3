"""Generate a Three.js codebase and proxy video directly from text."""
import argparse
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--prompt")
    inputs.add_argument("--prompt-file", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--backend", choices=("copilot", "codex", "openai"),
                        help="Coding agent (default: CVM_PROGRAM_BACKEND or copilot); "
                             "openai calls Responses API directly; codex uses Codex CLI")
    parser.add_argument("--model", help="Agent model (default: CVM_PROGRAM_MODEL or repository default)")
    parser.add_argument("--codex-auth", choices=("chatgpt", "api"),
                        help="Codex authentication (default: CVM_CODEX_AUTH or chatgpt); "
                             "chatgpt uses the signed-in subscription")
    args = parser.parse_args(argv)
    if args.codex_auth:
        import os
        if (args.backend or os.environ.get("CVM_PROGRAM_BACKEND", "copilot")) != "codex":
            parser.error("--codex-auth requires --backend codex.")
    prompt = (args.prompt_file.expanduser().read_text(encoding="utf-8")
              if args.prompt_file else args.prompt).strip()
    if not prompt:
        parser.error("The prompt must not be empty.")
    from cvm.program import generate
    output = args.output.expanduser().resolve()
    generate(prompt, output, backend=args.backend, model=args.model, codex_auth=args.codex_auth)
    print(f"Three.js codebase: {output / 'case'}")
    print(f"Three.js video: {output / 'proxy.mp4'}")


if __name__ == "__main__":
    main()
