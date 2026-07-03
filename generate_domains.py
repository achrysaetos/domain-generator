#!/usr/bin/env python3
"""Check whether a domain name is registered or available via RDAP."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

VERISIGN = "https://rdap.verisign.com/{tld}/v1/domain/{domain}"
BOOTSTRAP = "https://rdap.org/domain/{domain}"


def check_domain(domain: str, timeout: float = 8.0) -> str:
    """Return 'free', 'taken', or 'unknown' for a domain via RDAP."""
    domain = domain.lower()
    tld = domain.rsplit(".", 1)[-1] if "." in domain else ""
    if tld in ("com", "net"):
        url = VERISIGN.format(tld=tld, domain=domain.upper())
    else:
        url = BOOTSTRAP.format(domain=domain)
    req = urllib.request.Request(
        url, headers={"User-Agent": "domain-check/1.0", "Accept": "application/rdap+json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return "taken" if resp.status < 300 else "unknown"
    except urllib.error.HTTPError as e:
        return "free" if e.code == 404 else "unknown"
    except (urllib.error.URLError, TimeoutError, ValueError):
        return "unknown"


def append_free(domain: str, path: str) -> None:
    """Append a free domain to the JSON file, creating/rewriting as a dict."""
    data: dict[str, int] = {}
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            data = {}
    if domain in data:
        return
    data[domain] = 1
    tmp = f"{path}.tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def main() -> int:
    input_file = None
    domains = []
    for arg in sys.argv[1:]:
        if arg.endswith(".json") and os.path.isfile(arg):
            input_file = arg
        else:
            domains.append(arg)
    if input_file:
        with open(input_file) as f:
            domains = list(json.load(f).keys())
    elif not domains and not sys.stdin.isatty():
        domains = [ln.strip() for ln in sys.stdin if ln.strip()]

    if input_file:
        base = os.path.basename(input_file)
        free_path = os.path.join(os.path.dirname(input_file), f"free_{base}")
    else:
        free_path = "free_domains.json"

    for d in domains:
        if "." not in d:
            d = f"{d}.com"
        status = check_domain(d)
        print(f"{d:<32}{status}")
        if status == "free":
            append_free(d, free_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
