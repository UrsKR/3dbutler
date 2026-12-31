"""Web routes for offline metadata extraction (single model and library scan)."""

from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from ..library import Library, ModelEntry
from ..metadata_extract import (
    MetadataDiff,
    apply_metadata_update,
    extract_model_metadata,
    plan_metadata_update,
    read_3mf_image,
)
from .context import LibraryDep, ModelDep, WebDep

router = APIRouter()


def _join_parts(parts: list[str]) -> str:
    if len(parts) == 1:
        return parts[0]
    return f"{', '.join(parts[:-1])} and {parts[-1]}"


def _scan_library(library: Library) -> list[tuple[ModelEntry, MetadataDiff]]:
    findings: list[tuple[ModelEntry, MetadataDiff]] = []
    for model in sorted(library.models, key=lambda entry: entry.title.casefold()):
        extracted = extract_model_metadata(model.directory, root=library.root)
        diff = plan_metadata_update(model.record, extracted)
        if not diff.is_empty():
            findings.append((model, diff))
    return findings


@router.post("/models/{model_id}/extract-metadata")
async def extract_model_metadata_route(web: WebDep, library: LibraryDep, model: ModelDep):
    """Extract offline metadata from files of one model, filling only empty fields."""
    def _run():
        extracted = extract_model_metadata(model.directory, root=library.root)
        return apply_metadata_update(model.directory, extracted)

    diff = await run_in_threadpool(_run)
    if not diff.is_empty():
        web.state.add(model.directory)
        notice = f"Added {_join_parts(diff.summary_parts())} from files."
    else:
        notice = "No new metadata found in the files."
    return RedirectResponse(f"/models/{model.record.id}?{urlencode({'metadata': notice})}", status_code=303)


@router.get("/models/{model_id}/3mf-image/{name:path}")
async def threemf_image(model: ModelDep, name: str, entry: str = ""):
    """Serve an allowlisted embedded image directly from a `.3mf` archive of this model."""
    if not entry or not name.lower().endswith(".3mf") or name not in {f.name for f in model.files}:
        return PlainTextResponse("No such image.", status_code=404)
    found = await run_in_threadpool(read_3mf_image, model.directory / name, entry)
    if found is None:
        return PlainTextResponse("No such image.", status_code=404)
    data, media_type = found
    return Response(data, media_type=media_type, headers={"Cache-Control": "private, max-age=3600"})


@router.get("/metadata/scan")
async def metadata_scan(request: Request, web: WebDep, library: LibraryDep):
    """Read-only scan of all library models showing which empty fields can be filled from files."""
    findings = await run_in_threadpool(_scan_library, library)
    updated_param = request.query_params.get("updated")
    updated = int(updated_param) if updated_param and updated_param.isdigit() else None
    return web.render(
        request,
        "metadata_scan.html",
        findings=findings,
        total_models=len(library.models),
        updated=updated,
    )


@router.post("/metadata/apply")
async def metadata_apply(request: Request, web: WebDep, library: LibraryDep):
    """Apply offline metadata extraction to selected models only, filling only empty fields."""
    form = await request.form()
    selected_ids = list(dict.fromkeys(str(mid) for mid in form.getlist("model_id") if str(mid)))

    def _apply() -> list[ModelEntry]:
        changed: list[ModelEntry] = []
        for model_id in selected_ids:
            model = library.get(model_id)
            if model is None:
                continue
            extracted = extract_model_metadata(model.directory, root=library.root)
            diff = apply_metadata_update(model.directory, extracted)
            if not diff.is_empty():
                changed.append(model)
        return changed

    changed = await run_in_threadpool(_apply)
    for model in changed:
        web.state.add(model.directory)
    return RedirectResponse(f"/metadata/scan?updated={len(changed)}", status_code=303)
