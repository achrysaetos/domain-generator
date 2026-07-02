#!/usr/bin/env python3
"""Check whether a domain name is registered or available via RDAP."""

from __future__ import annotations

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


def main() -> int:
    domains = sys.argv[1:]
    if not domains and not sys.stdin.isatty():
        domains = [ln.strip() for ln in sys.stdin if ln.strip()]
    for d in domains:
        if "." not in d:
            d = f"{d}.com"
        print(f"{d:<32}{check_domain(d)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
