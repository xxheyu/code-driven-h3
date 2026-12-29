"""Record immutable inputs for resumable, multi-window inference."""

import hashlib
import json


def start(folder, resume, **request):
    """Reserve an empty workspace or verify the inputs of a previous run."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "request.json"
    if any(folder.iterdir()) and not (resume and path.is_file()):
        raise FileExistsError(f"Choose a fresh output directory or resume an existing run: {folder}")
    record(path, request)


def digest(path):
    if path is None:
        return None
    value = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def record(path, data):
    """Never mix a previous run's history with a changed request."""
    if path.exists():
        if json.loads(path.read_text()) != data:
            raise ValueError(f"Inputs changed since {path}. Choose a new output directory.")
    else:
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        temp.replace(path)
