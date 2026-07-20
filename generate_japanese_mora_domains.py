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
