# Japanese Mora Domain Dictionaries

## Goal

Create three reproducible JSON dictionaries of lowercase ASCII `.com` labels formed from one or two Japanese morae. The repository's domain checker adds `.com`, so the JSON keys must be bare labels and every value must be the integer `1`.

## Outputs

- `data/japanese_mora_traditional_1-2.json`
- `data/japanese_mora_extended_1-2.json`
- `data/japanese_mora_all_1-2.json`

Each output is a JSON object whose keys are unique, alphabetically sorted labels. Deduplication happens after romanization and concatenation. This intentionally collapses different mora sequences that yield the same domain label, such as the two-mora sequence `n` + `ya` and the single mora `nya`.

## Romanization

Use lowercase ASCII spellings based on the Hepburn-style main table in Japan's current *Romanization of Japanese* guidance (Cabinet Notification No. 4 of 2025):

- `shi`, `chi`, `tsu`, `fu`, and `ji` are used.
- Moraic `ん` is `n`.
- Modern standard homophones are collapsed: `ぢ` uses `ji`, `づ` uses `zu`, `ぢゃ/ぢゅ/ぢょ` use `ja/ju/jo`, and `を` uses `o`.
- Apostrophes, macrons, circumflexes, hyphens, kana, and uppercase letters are not domain labels and are not emitted.

The current official guidance does not standardize romanization for loanword-only sounds. The extended spellings below therefore use conventional ASCII Hepburn-like forms and are explicitly part of this project's data contract.

References:

- https://www.bunka.go.jp/seisaku/kokugo_nihongo/kokugo_shisaku/pdf/94336801_01.pdf
- https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/gairai/honbun01.html
- https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/gairai/honbun04.html
- https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/gairai/honbun05.html

## Inventories

### Traditional

The traditional inventory contains these 101 unique domain spellings:

```text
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
```

The generator creates all single entries and the Cartesian product of every ordered pair. No lexical or phonotactic filtering is applied to these base combinations.

### Extended

The extended inventory is cumulative: it contains every traditional mora plus these 33 loanword mora spellings from the first and second tables of the government's *Writing Loanwords* guidance:

```text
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
```

The generator again creates all single entries and every ordered pair from the cumulative inventory without lexical or phonotactic filtering. Unregulated rare combinations outside those official loanword tables, such as `kye`, `swi`, or `vyo`, are out of scope.

### All

The all inventory starts with the entire extended result and adds domain labels for the two context-dependent special morae:

1. **Sokuon (`っ/ッ`)**: generate a two-mora label for sokuon followed by every consonant-initial extended mora whose first consonant is an obstruent represented by `b`, `c`, `d`, `f`, `g`, `h`, `j`, `k`, `p`, `s`, `t`, `v`, or `z`. Repeat the first roman letter, following the current official rule. Examples: `ka` -> `kka`, `shi` -> `sshi`, `chi` -> `cchi`, `tsu` -> `ttsu`, and `va` -> `vva`. Do not emit a standalone sokuon label or geminate sonorants such as `n`, `m`, `r`, `y`, or `w`.
2. **Long-vowel mora (`ー`)**: for every vowel-bearing extended mora, generate the domain spelling formed by repeating its final vowel. Examples: `ka` -> `kaa`, `shi` -> `shii`, and `ko` -> `koo`. Do not emit a standalone long-vowel label. These outputs will normally collide with ordinary two-mora Cartesian labels such as `ka` + `a`; the final set deduplication is intentional.

No archaic kana, dialect-only sounds, alternate romanization systems, punctuation-bearing spellings, or sequences longer than two morae are included.

## Generator

Add `generate_japanese_mora_domains.py` at the repository root. It owns the explicit inventories and special-mora rules, generates all three dictionaries in one run, and writes deterministic UTF-8 JSON with two-space indentation and a trailing newline. It uses only the Python standard library.

The generator must reject invalid inventory entries before writing. Every mora spelling and output key must match `[a-z]+`; duplicate inventory entries are an error. Output generation itself uses sets so that domain-key collisions are deduplicated.

## Verification

Automated tests will verify:

- all three files parse as JSON objects;
- every value is exactly integer `1`;
- every key is lowercase ASCII matching `[a-z]+` and contains no `.com` suffix;
- JSON keys are sorted and unique;
- traditional inventory count is 101 before sequence generation;
- extended inventory is a strict superset of traditional and contains exactly the 33 specified additions;
- all output is a superset of extended output;
- representative entries and collisions are correct (`a`, `kya`, `nya`, `kka`, `sshi`, `cchi`, `kaa`);
- excluded forms such as `kye` are absent as single-mora entries;
- rerunning the generator produces byte-identical files.

Because an excluded single mora can still occur as the concatenation of two permitted morae, absence checks apply to the inventory rather than blindly to the final dictionary. For example, a final key does not preserve its mora segmentation.
