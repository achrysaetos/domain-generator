# domain-generator

A minimal RDAP-based domain availability checker. Standard library only, no dependencies.

*Tip: Easiest way is to just ask an AI to `Rank the 100 best domain/company names.` then feed it into the checker.*

## Usage

```bash
# arguments
python3 generate_domains.py data/words.json
python3 generate_domains.py google.com lavaglen.com

# stdin (one per line)
echo "moonbeam.io" | python3 generate_domains.py

# bare name -> .com
python3 generate_domains.py lavaglen
```

## Output

Each line: `<domain> <status>`, where status is one of:

| status   | meaning                              |
|----------|--------------------------------------|
| `free`   | RDAP returned 404 — not registered   |
| `taken`  | RDAP returned 2xx — registered       |
| `unknown`| network error or unexpected response |

## How it works

- `.com` / `.net` are queried directly against Verisign's RDAP server (fast, authoritative).
- All other TLDs go through the `rdap.org` bootstrap, which redirects to the registry's RDAP server.

`free` means *unregistered* — it does not indicate premium pricing, registry-held names, or trademark status. Verify before use.

## Files

- `generate_domains.py` — the checker.
- `words_dictionary.json` — a word list (not used by the checker; kept for reference).
