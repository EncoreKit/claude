#!/usr/bin/env python3
"""T0 gate: every docs URL the skill tells an agent to fetch must resolve.

Since 0.2.0 the platform files delegate SDK-owned facts to docs.encorekit.com. That turns a moved
or renamed doc page into a broken skill, and it will surface at integration time on a customer's
machine unless something checks it here first. This is the cheapest gate in the harness and the
only one that needs no run record, so it belongs on every commit.

    ./linkcheck.py                    # check the plugin's platform files and SKILL.md
    ./linkcheck.py --index            # also assert each URL appears in llms.txt
    ./linkcheck.py --json

Exit 0 when everything resolves, 1 otherwise.
"""

import argparse
import json
import pathlib
import re
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

PLUGIN = pathlib.Path(__file__).resolve().parents[2] / "plugins" / "integrate-encore"
URL_RE = re.compile(r"https://docs\.encorekit\.com[^\s)\]`\"'>]*")
LLMS_TXT = "https://docs.encorekit.com/llms.txt"
TIMEOUT = 20


def sources():
    files = [PLUGIN / "SKILL.md"]
    files += sorted((PLUGIN / "platforms").glob("*.md"))
    return [f for f in files if f.exists()]


def harvest():
    """url -> sorted list of files that reference it."""
    found = {}
    for f in sources():
        for raw in URL_RE.findall(f.read_text(encoding="utf-8")):
            url = raw.rstrip(".,;:")
            found.setdefault(url, set()).add(f.name)
    return {u: sorted(v) for u, v in sorted(found.items())}


def _ssl_context():
    """Prefer certifi when the interpreter has no usable root store.

    Without this the checker reports every URL as a failure on a machine whose Python was built
    against a trust store it cannot find, which reads as a docs outage and is not one.
    """
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return None


CTX = _ssl_context()


def _curl(url):
    """Fallback for interpreters with a broken trust store. curl has its own."""
    try:
        out = subprocess.run(
            ["curl", "-sSL", "-o", "/dev/null", "-w", "%{http_code} %{size_download}",
             "-m", str(TIMEOUT), url],
            capture_output=True, text=True, timeout=TIMEOUT + 5,
        )
        code, size = out.stdout.split()
        return int(code), int(size)
    except Exception as e:
        return 0, f"curl fallback failed: {e}"


def probe(url):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "encore-linkcheck/1"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=CTX) as r:
            return r.status, len(r.read())
    except urllib.error.HTTPError as e:
        return e.code, 0
    except ssl.SSLError:
        return _curl(url)
    except urllib.error.URLError as e:
        if isinstance(e.reason, ssl.SSLError):
            return _curl(url)
        return 0, str(e)
    except Exception as e:
        return 0, str(e)


def fetch_index():
    try:
        with urllib.request.urlopen(LLMS_TXT, timeout=TIMEOUT, context=CTX) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:
        try:
            out = subprocess.run(["curl", "-sSL", "-m", str(TIMEOUT), LLMS_TXT],
                                 capture_output=True, text=True, timeout=TIMEOUT + 5)
            return out.stdout or None
        except Exception:
            return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", action="store_true", help="also assert each URL is listed in llms.txt")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    urls = harvest()
    if not urls:
        print(f"no docs URLs found under {PLUGIN}", file=sys.stderr)
        return 1

    with ThreadPoolExecutor(max_workers=8) as pool:
        probed = dict(zip(urls, pool.map(probe, urls)))

    index = fetch_index() if args.index else None
    if args.index and index is None:
        print("could not fetch llms.txt; skipping the index assertion", file=sys.stderr)

    rows, failures = [], 0
    for url, files in urls.items():
        status, extra = probed[url]
        # 3xx here is a trailing-slash normalisation, not a defect.
        resolved = 200 <= status < 400
        indexed = None
        # The index files do not list themselves, so asking is meaningless for them.
        if index is not None and not url.endswith(("/llms.txt", "/llms-full.txt")):
            indexed = url.rstrip("/") in index or url.rstrip("/") + "/" in index
        bad = (not resolved) or (indexed is False and url.count("/") > 4)
        failures += bool(bad)
        rows.append({
            "url": url, "status": status, "resolved": resolved,
            "indexed": indexed, "referenced_by": files,
            "detail": extra if isinstance(extra, str) else None,
        })

    if args.json:
        print(json.dumps({"checked": len(rows), "failures": failures, "results": rows}, indent=2))
    else:
        for r in rows:
            mark = "ok  " if r["resolved"] else "FAIL"
            idx = "" if r["indexed"] is None else ("  [in llms.txt]" if r["indexed"] else "  [NOT in llms.txt]")
            print(f"  {mark} {r['status']:<4} {r['url']}{idx}")
            if not r["resolved"]:
                print(f"        referenced by {', '.join(r['referenced_by'])}")
                if r["detail"]:
                    print(f"        {r['detail']}")
        print(f"\n  {len(rows) - failures}/{len(rows)} resolved, across {len(sources())} skill files")

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
