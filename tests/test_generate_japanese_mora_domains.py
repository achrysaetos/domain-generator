from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import generate_japanese_mora_domains as generator


EXPECTED_TRADITIONAL_MORAE = tuple(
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

EXPECTED_EXTENDED_ADDITIONS = tuple(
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


class InventoryTests(unittest.TestCase):
    def test_inventories_match_approved_spellings(self) -> None:
        self.assertEqual(generator.TRADITIONAL_MORAE, EXPECTED_TRADITIONAL_MORAE)
        self.assertEqual(generator.EXTENDED_ADDITIONS, EXPECTED_EXTENDED_ADDITIONS)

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


class SerializationTests(unittest.TestCase):
    def test_writer_preserves_canonical_lf_bytes_when_text_writes_translate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_directory = Path(temporary_directory)
            original_write_text = Path.write_text

            def write_text_with_crlf(
                path: Path,
                data: str,
                *args: object,
                **kwargs: object,
            ) -> int:
                return original_write_text(
                    path,
                    data.replace("\n", "\r\n"),
                    *args,
                    **kwargs,
                )

            with patch.object(Path, "write_text", write_text_with_crlf):
                paths = generator.write_dictionaries(output_directory)

            expected = generator.build_dictionaries()
            for tier, path in paths.items():
                with self.subTest(tier=tier):
                    payload = json.dumps(expected[tier], indent=2, ensure_ascii=True) + "\n"
                    self.assertEqual(path.read_bytes(), payload.encode("utf-8"))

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
                payload = json.dumps(expected[tier], indent=2, ensure_ascii=True) + "\n"
                self.assertEqual(path.read_bytes(), payload.encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
