# Japanese Mora Domain Dictionaries Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate three deterministic, deduplicated JSON dictionaries containing bare `.com` labels for one- and two-mora Japanese sequences.

**Architecture:** A standard-library Python generator owns explicit traditional and extended mora inventories, validates them, constructs label sets, and adds context-dependent sokuon and long-vowel labels for the all tier. A `unittest` suite verifies the linguistic contract, exact counts, deterministic serialization, and checked-in artifacts.

**Tech Stack:** Python 3 standard library (`json`, `pathlib`, `re`, `unittest`, `tempfile`); JSON.

## Global Constraints

- Emit bare lowercase ASCII labels; never include `.com` in a key.
- Map every JSON key to the integer `1`.
- Generate every single mora and every ordered two-mora Cartesian combination for each base inventory.
- Deduplicate after romanization and concatenation.
- Traditional inventory contains exactly the 101 spellings in the approved design.
- Extended inventory is cumulative and adds exactly the 33 spellings in the approved design.
- All inventory adds context-valid sokuon and long-vowel labels, without standalone labels for either special mora.
- Output JSON is alphabetically sorted, two-space indented, UTF-8, and terminated by one newline.
- Use only the Python standard library.
- Design source: `docs/superpowers/specs/2026-07-20-japanese-mora-domain-dictionaries-design.md`.

## File Structure

- Create `generate_japanese_mora_domains.py`: inventories, validation, label generation, deterministic JSON writing, and CLI entry point.
- Create `tests/test_generate_japanese_mora_domains.py`: unit and artifact regression tests.
- Create `data/japanese_mora_traditional_1-2.json`: generated traditional dictionary.
- Create `data/japanese_mora_extended_1-2.json`: generated cumulative extended dictionary.
- Create `data/japanese_mora_all_1-2.json`: generated cumulative complete dictionary.

---

### Task 1: Mora inventories and label generation

**Files:**

- Create: `generate_japanese_mora_domains.py`
- Create: `tests/test_generate_japanese_mora_domains.py`

**Interfaces:**

- Consumes: no earlier implementation tasks.
- Produces: `TRADITIONAL_MORAE: tuple[str, ...]`, `EXTENDED_ADDITIONS: tuple[str, ...]`, `EXTENDED_MORAE: tuple[str, ...]`, `validate_inventory(name: str, morae: Sequence[str]) -> None`, `build_base_labels(morae: Sequence[str]) -> set[str]`, `build_all_labels(morae: Sequence[str]) -> set[str]`, and `build_dictionaries() -> dict[str, dict[str, int]]`.

- [ ] **Step 1: Write the failing generator tests**

Create `tests/test_generate_japanese_mora_domains.py`:

```python
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import generate_japanese_mora_domains as generator


class InventoryTests(unittest.TestCase):
    def test_inventory_sizes_and_relationships(self) -> None:
        self.assertEqual(len(generator.TRADITIONAL_MORAE), 101)
        self.assertEqual(len(set(generator.TRADITIONAL_MORAE)), 101)
        self.assertEqual(len(generator.EXTENDED_ADDITIONS), 33)
        self.assertEqual(len(set(generator.EXTENDED_ADDITIONS)), 33)
        self.assertEqual(len(generator.EXTENDED_MORAE), 134)
        self.assertTrue(
            set(generator.TRADITIONAL_MORAE)
            < set(generator.EXTENDED_MORAE)
        )
        self.assertTrue(
            set(generator.EXTENDED_ADDITIONS)
            <= set(generator.EXTENDED_MORAE)
        )
        self.assertNotIn("kye", generator.EXTENDED_MORAE)

    def test_invalid_and_duplicate_inventory_entries_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "invalid"):
            generator.validate_inventory("bad", ("ka", "KA"))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            generator.validate_inventory("bad", ("ka", "ka"))


class LabelGenerationTests(unittest.TestCase):
    def test_base_dictionary_counts_and_collisions(self) -> None:
        dictionaries = generator.build_dictionaries()

        self.assertEqual(len(dictionaries["traditional"]), 10_294)
        self.assertEqual(len(dictionaries["extended"]), 18_082)
        self.assertEqual(dictionaries["traditional"]["a"], 1)
        self.assertEqual(dictionaries["traditional"]["kya"], 1)
        self.assertEqual(dictionaries["traditional"]["nya"], 1)
        self.assertEqual(dictionaries["extended"]["fa"], 1)
        self.assertEqual(dictionaries["extended"]["kwaye"], 1)
        self.assertTrue(
            dictionaries["traditional"].keys()
            <= dictionaries["extended"].keys()
        )

    def test_all_dictionary_adds_special_mora_labels(self) -> None:
        dictionaries = generator.build_dictionaries()
        all_labels = dictionaries["all"]

        self.assertEqual(len(all_labels), 18_178)
        self.assertTrue(dictionaries["extended"].keys() <= all_labels.keys())
        for label in ("kka", "sshi", "cchi", "ttsu", "vva", "kaa"):
            self.assertEqual(all_labels[label], 1)

    def test_every_key_is_a_bare_ascii_label_with_integer_value(self) -> None:
        for dictionary in generator.build_dictionaries().values():
            for key, value in dictionary.items():
                self.assertRegex(key, r"\A[a-z]+\Z")
                self.assertNotIn(".com", key)
                self.assertIs(type(value), int)
                self.assertEqual(value, 1)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests to verify the missing module fails**

Run: `python3 -m unittest tests/test_generate_japanese_mora_domains.py -v`

Expected: `ModuleNotFoundError: No module named 'generate_japanese_mora_domains'`.

- [ ] **Step 3: Implement inventories, validation, and label construction**

Create `generate_japanese_mora_domains.py`:

```python
#!/usr/bin/env python3
"""Generate domain dictionaries from one- and two-mora Japanese sequences."""

from __future__ import annotations

import re
from collections.abc import Sequence

TRADITIONAL_MORAE = tuple(
    """
    a i u e o
    ka ki ku ke ko
    sa shi su se so
    ta chi tsu te to
    na ni nu ne no
    ha hi fu he ho
    ma mi mu me mo
    ya yu yo
    ra ri ru re ro
    wa
    ga gi gu ge go
    za ji zu ze zo
    da de do
    ba bi bu be bo
    pa pi pu pe po
    kya kyu kyo
    sha shu sho
    cha chu cho
    nya nyu nyo
    hya hyu hyo
    mya myu myo
    rya ryu ryo
    gya gyu gyo
    ja ju jo
    bya byu byo
    pya pyu pyo
    n
    """.split()
)

EXTENDED_ADDITIONS = tuple(
    """
    she je che
    tsa tse tso
    ti di
    fa fi fe fo
    dyu
    ye
    wi we wo
    kwa kwi kwe kwo
    gwa
    tsi
    tu du
    va vi vu ve vo
    tyu fyu vyu
    """.split()
)

EXTENDED_MORAE = TRADITIONAL_MORAE + EXTENDED_ADDITIONS
SOKUON_INITIALS = frozenset("bcdfghjkpstvz")
ASCII_LABEL = re.compile(r"[a-z]+\Z")


def validate_inventory(name: str, morae: Sequence[str]) -> None:
    """Raise ValueError if an inventory contains invalid or duplicate spellings."""
    invalid = [mora for mora in morae if ASCII_LABEL.fullmatch(mora) is None]
    if invalid:
        raise ValueError(f"{name} inventory has invalid entries: {invalid}")
    if len(morae) != len(set(morae)):
        raise ValueError(f"{name} inventory has duplicate entries")


def build_base_labels(morae: Sequence[str]) -> set[str]:
    """Return all unique labels made from one mora or an ordered mora pair."""
    return set(morae) | {first + second for first in morae for second in morae}


def build_all_labels(morae: Sequence[str]) -> set[str]:
    """Add context-valid sokuon and long-vowel labels to the base labels."""
    labels = build_base_labels(morae)
    labels.update(mora[0] + mora for mora in morae if mora[0] in SOKUON_INITIALS)
    labels.update(mora + mora[-1] for mora in morae)
    return labels


def as_dictionary(labels: set[str]) -> dict[str, int]:
    """Return labels as a sorted insertion-ordered JSON-ready dictionary."""
    return {label: 1 for label in sorted(labels)}


def build_dictionaries() -> dict[str, dict[str, int]]:
    """Build the traditional, cumulative extended, and complete dictionaries."""
    validate_inventory("traditional", TRADITIONAL_MORAE)
    validate_inventory("extended additions", EXTENDED_ADDITIONS)
    validate_inventory("extended", EXTENDED_MORAE)
    return {
        "traditional": as_dictionary(build_base_labels(TRADITIONAL_MORAE)),
        "extended": as_dictionary(build_base_labels(EXTENDED_MORAE)),
        "all": as_dictionary(build_all_labels(EXTENDED_MORAE)),
    }
```

- [ ] **Step 4: Run the focused tests and verify they pass**

Run: `python3 -m unittest tests/test_generate_japanese_mora_domains.py -v`

Expected: 5 tests run and `OK`.

- [ ] **Step 5: Commit the tested generator core**

```bash
git add generate_japanese_mora_domains.py tests/test_generate_japanese_mora_domains.py
git commit -m "feat: generate Japanese mora domain labels"
```

---

### Task 2: Deterministic JSON artifacts

**Files:**

- Modify: `generate_japanese_mora_domains.py`
- Modify: `tests/test_generate_japanese_mora_domains.py`
- Create: `data/japanese_mora_traditional_1-2.json`
- Create: `data/japanese_mora_extended_1-2.json`
- Create: `data/japanese_mora_all_1-2.json`

**Interfaces:**

- Consumes: `build_dictionaries() -> dict[str, dict[str, int]]` from Task 1.
- Produces: `OUTPUT_FILES: dict[str, str]`, `write_dictionaries(output_dir: Path) -> dict[str, Path]`, and `main() -> int`; the three checked-in JSON artifacts.

- [ ] **Step 1: Add failing serialization and artifact tests**

Add these imports to `tests/test_generate_japanese_mora_domains.py`:

```python
import json
import tempfile
```

Add this class before the `if __name__ == "__main__"` block:

```python
class SerializationTests(unittest.TestCase):
    def test_writer_emits_sorted_deterministic_json(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_directory = Path(temporary_directory)
            paths = generator.write_dictionaries(output_directory)
            first_bytes = {tier: path.read_bytes() for tier, path in paths.items()}

            second_paths = generator.write_dictionaries(output_directory)

            self.assertEqual(set(paths), {"traditional", "extended", "all"})
            for tier, path in second_paths.items():
                contents = path.read_text(encoding="utf-8")
                parsed = json.loads(contents)
                self.assertEqual(first_bytes[tier], path.read_bytes())
                self.assertTrue(contents.endswith("\n"))
                self.assertFalse(contents.endswith("\n\n"))
                self.assertEqual(list(parsed), sorted(parsed))
                self.assertEqual(parsed, generator.build_dictionaries()[tier])

    def test_checked_in_artifacts_match_generator(self) -> None:
        expected = generator.build_dictionaries()
        for tier, filename in generator.OUTPUT_FILES.items():
            path = ROOT / "data" / filename
            with self.subTest(tier=tier):
                self.assertTrue(path.is_file())
                self.assertEqual(
                    json.loads(path.read_text(encoding="utf-8")),
                    expected[tier],
                )
```

- [ ] **Step 2: Run the new tests and verify the writer is missing**

Run: `python3 -m unittest tests/test_generate_japanese_mora_domains.py -v`

Expected: 5 earlier tests pass and 2 serialization tests error because `write_dictionaries` and `OUTPUT_FILES` do not exist.

- [ ] **Step 3: Implement deterministic atomic JSON writing and the CLI**

Add these imports to `generate_japanese_mora_domains.py`:

```python
import json
import os
from pathlib import Path
```

Add this constant below `ASCII_LABEL`:

```python
OUTPUT_FILES = {
    "traditional": "japanese_mora_traditional_1-2.json",
    "extended": "japanese_mora_extended_1-2.json",
    "all": "japanese_mora_all_1-2.json",
}
```

Append these functions and the CLI block:

```python
def write_dictionaries(output_dir: Path = Path("data")) -> dict[str, Path]:
    """Write all dictionaries atomically and return their paths by tier."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for tier, dictionary in build_dictionaries().items():
        path = output_dir / OUTPUT_FILES[tier]
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        payload = json.dumps(dictionary, indent=2, ensure_ascii=True) + "\n"
        try:
            temporary_path.write_text(payload, encoding="utf-8")
            os.replace(temporary_path, path)
        finally:
            temporary_path.unlink(missing_ok=True)
        paths[tier] = path
    return paths


def main() -> int:
    """Generate the repository data files and print their key counts."""
    dictionaries = build_dictionaries()
    paths = write_dictionaries()
    for tier in ("traditional", "extended", "all"):
        print(f"{paths[tier]}: {len(dictionaries[tier])} labels")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Generate the three checked-in dictionaries**

Run: `python3 generate_japanese_mora_domains.py`

Expected:

```text
data/japanese_mora_traditional_1-2.json: 10294 labels
data/japanese_mora_extended_1-2.json: 18082 labels
data/japanese_mora_all_1-2.json: 18178 labels
```

- [ ] **Step 5: Run the complete automated test suite**

Run: `python3 -m unittest discover -s tests -v`

Expected: 7 tests run and `OK`.

- [ ] **Step 6: Verify artifacts and regeneration independently**

Run:

```bash
python3 generate_japanese_mora_domains.py
python3 -m unittest discover -s tests -v
git diff --check
git status --short
```

Expected: the same three counts, 7 passing tests, no whitespace errors, and only the intended generator, test, plan, and three data files changed since the design commit.

- [ ] **Step 7: Commit the deterministic artifacts**

```bash
git add generate_japanese_mora_domains.py tests/test_generate_japanese_mora_domains.py data/japanese_mora_traditional_1-2.json data/japanese_mora_extended_1-2.json data/japanese_mora_all_1-2.json
git commit -m "data: add Japanese mora domain dictionaries"
```
