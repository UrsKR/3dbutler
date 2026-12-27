"""What is said when a record could not be read or written."""

from pathlib import Path

from fastapi.responses import JSONResponse

from ..sidecar import SidecarError


def reason(directory: Path, exc: Exception) -> str:
    """INE-34: why the record of a model or group could not be read or written."""
    if not directory.is_dir():
        return f"The folder “{directory.name}” is no longer there. Rescan the library."
    if isinstance(exc, SidecarError):
        return f"The record cannot be read ({exc})."
    return exc.strerror or str(exc)


def not_saved(directory: Path, exc: Exception) -> JSONResponse:
    return JSONResponse({"error": f"The change could not be saved: {reason(directory, exc)}"}, status_code=500)
