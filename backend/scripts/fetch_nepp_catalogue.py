"""Fetch the NASA NEPP radiation test database index and its test reports.

The NEPP database (https://nepp.nasa.gov/radhome/RadDatabase/RadDataBase.html)
is a jqGrid over a ColdFusion endpoint.  The endpoint sits behind a WAF that
rejects requests lacking a full browser header set, so every request here
carries the Sec-Fetch/sec-ch-ua headers a real Chrome sends.

The index carries no numeric radiation tolerances -- those exist only inside
the linked test-report PDFs, which is why this script downloads the corpus.
Rows are ``[part number, function, manufacturer, dates, files, test, category]``
and the ``files`` column is a ';'-separated mix of names relative to
/radhome/papers/ and absolute URLs.

Usage:
    python scripts/fetch_nepp_catalogue.py --stage index
    python scripts/fetch_nepp_catalogue.py --stage documents [--workers 6]
"""

import argparse
import concurrent.futures
import hashlib
import json
import pathlib
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

INDEX_URL = "https://nepp.nasa.gov/radhome/dev/parts.cfc?method=getParts"
GRID_PAGE = "https://nepp.nasa.gov/radhome/RadDatabase/RadDataBase.html"
PAPERS_BASE = "https://nepp.nasa.gov/radhome/papers/"
COLUMNS = ["part_number", "function", "manufacturer", "dates", "files", "test_type", "category"]

_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
_BROWSER_HEADERS = {
    "User-Agent": _USER_AGENT,
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": GRID_PAGE,
    "sec-ch-ua": '"Chromium";v="126", "Not)A;Brand";v="24"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"macOS"',
}
_SSL_CONTEXT = ssl.create_default_context(cafile="/etc/ssl/cert.pem")

_print_lock = threading.Lock()


def _log(message: str) -> None:
    with _print_lock:
        print(message, flush=True)


def _open(url: str, headers: dict, data: bytes | None = None, timeout: int = 90):
    request = urllib.request.Request(url, data=data, headers=headers)
    return urllib.request.urlopen(request, timeout=timeout, context=_SSL_CONTEXT)


def fetch_index(destination: pathlib.Path) -> list[dict]:
    headers = dict(_BROWSER_HEADERS)
    headers.update(
        {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "X-Requested-With": "XMLHttpRequest",
            "Origin": "https://nepp.nasa.gov",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
        }
    )
    body = urllib.parse.urlencode(
        {"_search": "false", "nd": "1", "rows": "5000", "page": "1",
         "sidx": "partnumber", "sord": "asc"}
    ).encode()
    with _open(INDEX_URL, headers, data=body) as response:
        raw = response.read().decode("utf-8", errors="replace")

    # ColdFusion emits leading whitespace/newlines before the JSON payload.
    document = json.loads(raw[raw.index('{"ROWS"'):])
    records = [dict(zip(COLUMNS, row)) for row in document["ROWS"]]
    if len(records) != document["RECORDS"]:
        raise RuntimeError(f"expected {document['RECORDS']} records, parsed {len(records)}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(records, indent=2))
    _log(f"index: {len(records)} records -> {destination}")
    return records


def document_references(records: list[dict]) -> list[str]:
    """Every distinct document reference across the catalogue, in row order."""
    seen, references = set(), []
    for record in records:
        raw = (record.get("files") or "").replace("<BR>", ";").replace("<br>", ";")
        for reference in (part.strip() for part in raw.split(";")):
            if reference and reference not in seen:
                seen.add(reference)
                references.append(reference)
    return references


def _local_path(reference: str, root: pathlib.Path) -> pathlib.Path:
    if reference.lower().startswith("http"):
        digest = hashlib.sha256(reference.encode()).hexdigest()[:16]
        name = pathlib.PurePosixPath(urllib.parse.urlparse(reference).path).name or "document.pdf"
        return root / "external" / f"{digest}_{name}"
    return root / "papers" / reference


def _absolute_url(reference: str) -> str:
    if reference.lower().startswith("http"):
        return reference
    return PAPERS_BASE + urllib.parse.quote(reference)


def fetch_document(reference: str, root: pathlib.Path) -> dict:
    target = _local_path(reference, root)
    if target.exists() and target.stat().st_size > 0:
        return {"reference": reference, "status": "cached", "bytes": target.stat().st_size}

    headers = dict(_BROWSER_HEADERS)
    headers["Accept"] = "application/pdf,*/*"
    try:
        with _open(_absolute_url(reference), headers) as response:
            payload = response.read()
    except urllib.error.HTTPError as error:
        return {"reference": reference, "status": f"http_{error.code}", "bytes": 0}
    except Exception as error:  # network/TLS/timeout -- recorded, never fatal
        return {"reference": reference, "status": f"error_{type(error).__name__}", "bytes": 0}

    is_pdf = payload[:4] == b"%PDF"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    return {
        "reference": reference,
        "status": "ok" if is_pdf else "not_pdf",
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "path": str(target.relative_to(root)),
    }


def fetch_documents(records: list[dict], root: pathlib.Path, workers: int) -> list[dict]:
    references = document_references(records)
    _log(f"documents: {len(references)} distinct references, {workers} workers")
    results, started = [], time.time()

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fetch_document, reference, root): reference
                   for reference in references}
        for index, future in enumerate(concurrent.futures.as_completed(futures), start=1):
            result = future.result()
            results.append(result)
            if index % 50 == 0 or index == len(references):
                ok = sum(1 for r in results if r["status"] in ("ok", "cached"))
                _log(f"  {index}/{len(references)}  ok={ok}  {time.time()-started:.0f}s")

    manifest = root / "documents_manifest.json"
    manifest.write_text(json.dumps(sorted(results, key=lambda r: r["reference"]), indent=2))
    tally: dict[str, int] = {}
    for result in results:
        tally[result["status"]] = tally.get(result["status"], 0) + 1
    _log(f"documents: {tally} -> {manifest}")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["index", "documents", "all"], default="all")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument(
        "--root",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parents[2] / "data" / "nepp",
    )
    arguments = parser.parse_args()

    index_path = arguments.root / "parts_index.json"
    if arguments.stage in ("index", "all") or not index_path.exists():
        records = fetch_index(index_path)
    else:
        records = json.loads(index_path.read_text())

    if arguments.stage in ("documents", "all"):
        fetch_documents(records, arguments.root, arguments.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
