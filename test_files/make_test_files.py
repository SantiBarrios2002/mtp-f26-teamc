#!/usr/bin/env python3
"""Generate the test battery files for QM / SRI / MRM / NM (stdlib only, seeded: same bytes everywhere).

    python3 test_files/make_test_files.py           # writes test_files/p2p/*.txt, nm/*.txt, MANIFEST.md5, plan.csv
    python3 test_files/make_test_files.py --check   # regenerate in memory and compare with the files on disk

p2p/ = files for the point-to-point modes (QM, SRI, MRM all use the same p2p.py transfer).
nm/  = files for NM (NMP-1 caps the file at 854 bytes; nm_over_855B.txt is truncated to 854 with a warning).

The sender sends the LARGEST .txt at the stick root, so put one file at a time on the stick
(test_files/stage.sh does that on a Pi). The files themselves are git-ignored: rerun this script
and compare with MANIFEST.md5 (tracked) to be sure every copy is identical.

Time estimates (plan.csv) use the p2p.py framing: zlib level 6 (stored blocks when it does not
shrink), 28 payload bytes per 32-byte packet, and the per-packet times this battery measured on the
desk on 10-Dec-26 (boxes close together, medians of blocks S/R): 2.15 ms at 250k, 0.85 at 1m, 0.70 at 2m
(2m spread 0.65-0.88). At distance retries add to them: re-measure with block B and update PACKET_MS.
"""

import argparse
import csv
import hashlib
import math
import random
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261210

CHUNK = 28                                              # mtp/p2p.py: 32-byte payload - 4-byte header
PACKET_MS = {"250k": 2.15, "1m": 0.85, "2m": 0.70}      # desk 10-Dec-26 (battery S/R, medians)
ROUND_S = {"qm": None, "sri": 120, "mrm": 120}          # rules: SRI/MRM round 2 min (NM 5 min)
NM_MAX = 854                                            # NMP-1: 32 chunks x 27 B - 10-byte header

# --------------------------------------------------------------------------------- text sources --
# Common English words (rough frequency order) + some project words; sampled with Zipf weights so
# the text compresses like real prose (zlib ~2.5-3x) without shipping a copyrighted corpus.
WORDS = """
the of and to a in is it you that he was for on are with as I his they be at one have this from
or had by hot word but what some we can out other were all there when up use your how said an each
she which do their time if will way about many then them write would like so these her long make
thing see him two has look more day could go come did number sound no most people my over know
water than call first who may down side been now find any new work part take get place made live
where after back little only round man year came show every good me give our under name very
through just form sentence great think say help low line differ turn cause much mean before move
right boy old too same tell does set three want air well also play small end put home read hand
port large spell add even land here must big high such follow act why ask men change went light
kind off need house picture try us again animal point mother world near build self earth father
head stand own page should country found answer school grow study still learn plant cover food sun
four between state keep eye never last let thought city tree cross farm hard start might story saw
far sea draw left late run while press close night real life few north open seem together next
white children begin got walk example ease paper group always music those both mark often letter
until mile river car feet care second book carry took science eat room friend began idea fish
mountain stop once base hear horse cut sure watch color face wood main enough plain girl usual
young ready above ever red list though feel talk bird soon body dog family direct pose leave song
measure door product black short numeral class wind question happen complete ship area half rock
order fire south problem piece told knew pass since top whole king space heard best hour better
true during hundred five remember step early hold west ground interest reach fast verb sing listen
six table travel less morning ten simple several vowel toward war lay against pattern slow center
love person money serve appear road map rain rule govern pull cold notice voice unit power town
fine certain fly fall lead cry dark machine note wait plan figure star box noun field rest correct
able pound done beauty drive stood contain front teach week final gave green oh quick develop ocean
warm free minute strong special mind behind clear tail produce fact street inch multiply nothing
course stay wheel full force blue object decide surface deep moon island foot system busy test
record boat common gold possible plane stead dry wonder laugh thousand ago ran check game shape
equate miss brought heat snow tire bring yes distant fill east paint language among radio antenna
packet channel receiver sender battery stick file box link signal noise team board power hop rim
""".split()

UTF8_PHRASES = [
    "La radio envía el fichero por el canal setenta y cuatro.",
    "L'equip C prova l'enllaç de ràdio a la terrassa de l'escola.",
    "Ça marche très bien, même à deux cents mètres.",
    "Die Übertragung läuft über fünf Kanäle, schön schnell.",
    "Η κεραία είναι κάθετη και ψηλά στον τοίχο.",
    "Передатчик отправляет пакет и ждёт подтверждения.",
    "无线电模块发送数据包，接收端回复确认。",
    "電池の電圧を確認してから送信を始めます。",
    "الهوائي عمودي ومرتفع على الجدار.",
    "안테나는 벽 위쪽에 수직으로 붙어 있습니다.",
    "Ñandú, pingüino, acción, corazón, ¿qué tal? ¡Hola!",
    "Emoji test: 📡 🔋 ✅ ❌ 🚀 — math ∑ ∞ ≤ ≥ ≠ ±, money € £ ¥.",
]


def zipf_weights(n):
    return [1.0 / (k + 1) ** 1.05 for k in range(n)]


def english(rng, nbytes, newlines=True):
    """Prose-like English: sentences of Zipf-sampled words, wrapped at 72 columns, blank line per paragraph."""
    weights = zipf_weights(len(WORDS))
    out, size, col = [], 0, 0
    while size < nbytes + 200:
        for _ in range(rng.randint(3, 7)):                       # a paragraph
            words = rng.choices(WORDS, weights, k=rng.randint(6, 18))
            words[0] = words[0].capitalize()
            for i in range(2, len(words) - 2):
                if rng.random() < 0.06:
                    words[i] += ","
            sentence = " ".join(words) + rng.choice([".", ".", ".", ".", "?", "!"])
            for word in sentence.split(" "):
                if newlines and col and col + 1 + len(word) > 72:
                    out.append("\n"); size += 1; col = 0
                elif col:
                    out.append(" "); size += 1; col += 1
                out.append(word); size += len(word); col += len(word)
        if newlines:
            out.append("\n\n"); size += 2; col = 0
        else:
            out.append(" "); size += 1
    return "".join(out)


def fit(data: bytes, nbytes: int, pad=b"\n") -> bytes:
    """Exactly nbytes: cut, and if the cut split a UTF-8 character, drop it and pad."""
    data = data[:nbytes]
    text = data.decode("utf-8", errors="ignore").encode("utf-8")
    return text + pad * (nbytes - len(text))


# ----------------------------------------------------------------------------------- the files --
def p2p_files(rng):
    f = {}
    for name, n in [("1k", 1_000), ("10k", 10_000), ("100k", 100_000), ("500k", 500_000),
                    ("1M", 1_000_000), ("2M", 2_000_000)]:
        f[f"en_{name}.txt"] = ("English prose, LF", fit(english(rng, n).encode(), n))
    # pretest-like: a highly repetitive numbered file (the 9-Dec pretest file compressed ~30x)
    lines, i = [], 0
    while sum(map(len, lines)) < 1_200_000:
        lines.append(f"Line {i:07d}: Team C radio link test, the quick brown fox jumps over the lazy dog.\n")
        i += 1
    f["rep_1M2.txt"] = ("repetitive numbered lines (pretest-like, high ratio)", fit("".join(lines).encode(), 1_200_000))
    printable = [chr(c) for c in range(32, 127)]
    for name, n in [("100k", 100_000), ("500k", 500_000), ("1M", 1_000_000)]:
        body = "\n".join("".join(rng.choices(printable, k=79)) for _ in range(n // 80 + 1))
        f[f"rnd_{name}.txt"] = ("random printable ASCII (barely compressible)", fit(body.encode(), n))
    f["bin_100k.txt"] = ("random bytes 0-255 (incompressible: stored blocks)", rng.randbytes(100_000))
    utf8 = "".join(rng.choice(UTF8_PHRASES) + (" " + english(rng, 60, newlines=False)[:60] + "\n")
                   for _ in range(2000))
    f["utf8_100k.txt"] = ("multilingual UTF-8 (accents, Greek, Cyrillic, CJK, Arabic, emoji), no BOM", fit(utf8.encode(), 100_000))
    crlf = english(rng, 50_000).replace("\n", "\r\n").encode()
    f["utf8bom_crlf_50k.txt"] = ("UTF-8 with BOM, CRLF line ends", b"\xef\xbb\xbf" + fit(crlf, 50_000 - 3, pad=b" "))
    u16 = "".join(rng.choice(UTF8_PHRASES) + " " + english(rng, 200, newlines=False)[:200] + "\n"
                  for _ in range(300)).encode("utf-16-le")
    f["utf16le_bom_100k.txt"] = ("UTF-16 LE with BOM", b"\xff\xfe" + u16[:100_000 - 2])
    f["longline_100k.txt"] = ("one 100 kB line, no newline at all", english(rng, 100_000, newlines=False).encode()[:100_000])
    f["tiny_1B.txt"] = ("one byte", b"A")
    f["empty_0B.txt"] = ("empty file (0 bytes)", b"")
    return f


def nm_files(rng):
    f = {}
    for n in (100, 500, NM_MAX):
        tag = "max_854B" if n == NM_MAX else f"{n}B"
        f[f"nm_en_{tag}.txt"] = ("English prose" + (" (NMP-1 maximum)" if n == NM_MAX else ""), fit(english(rng, n).encode(), n))
    f["nm_over_855B.txt"] = ("one byte over the NMP-1 limit: NM sends the first 854 B (warning)",
                             fit(english(rng, NM_MAX + 1).encode(), NM_MAX + 1))
    f["nm_utf8_500B.txt"] = ("multilingual UTF-8", fit("\n".join(rng.sample(UTF8_PHRASES, len(UTF8_PHRASES))).encode() * 2, 500))
    f["nm_rnd_500B.txt"] = ("random printable ASCII", "".join(rng.choices([chr(c) for c in range(32, 127)], k=500)).encode())
    f["nm_bin_500B.txt"] = ("random bytes 0-255", rng.randbytes(500))
    f["nm_tiny_1B.txt"] = ("one byte", b"A")
    return f


def wire_size(data):
    """Bytes on air for p2p.py with compression on (mtp/codec.py)."""
    z = zlib.compress(data, 6)
    return len(z) if len(z) < len(data) else len(zlib.compress(data, 0))


def build():
    rng = random.Random(SEED)
    return {"p2p": p2p_files(rng), "nm": nm_files(rng)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="compare the files on disk with a fresh build")
    args = ap.parse_args()
    sets = build()

    if args.check:
        bad = 0
        for folder, files in sets.items():
            for name, (_, data) in files.items():
                p = HERE / folder / name
                ok = p.exists() and p.read_bytes() == data
                bad += not ok
                if not ok:
                    print(f"DIFFERENT or missing: {folder}/{name}")
        print("all files identical" if not bad else f"{bad} file(s) differ")
        return 1 if bad else 0

    manifest, rows = [], []
    print(f"{'file':28} {'bytes':>9} {'on air':>9} {'ratio':>6} {'packets':>7}  est. s @250k / 1m / 2m")
    for folder, files in sets.items():
        (HERE / folder).mkdir(exist_ok=True)
        for name, (what, data) in files.items():
            (HERE / folder / name).write_bytes(data)
            manifest.append(f"{hashlib.md5(data).hexdigest()}  {folder}/{name}")
            if folder == "nm":
                rows.append(dict(file=f"nm/{name}", bytes=len(data), content=what, modes="nm",
                                 on_air="", ratio="", packets="", s_250k="", s_1m="", s_2m=""))
                print(f"{folder + '/' + name:28} {len(data):>9}   (NM: no compression, 27 B chunks, 1 Mbps fixed)")
                continue
            air = wire_size(data)
            packets = max(1, math.ceil(air / CHUNK))
            est = {r: packets * ms / 1000 for r, ms in PACKET_MS.items()}
            ratio = len(data) / air if air else 0
            rows.append(dict(file=f"p2p/{name}", bytes=len(data), content=what, modes="qm sri mrm",
                             on_air=air, ratio=f"{ratio:.2f}", packets=packets,
                             **{f"s_{r}": f"{s:.1f}" for r, s in est.items()}))
            late = " (over the 2-min round at 250k)" if est["250k"] > 120 else ""
            print(f"{folder + '/' + name:28} {len(data):>9} {air:>9} {ratio:>6.2f} {packets:>7}  "
                  f"{est['250k']:6.1f} / {est['1m']:5.1f} / {est['2m']:5.1f}{late}")
    (HERE / "MANIFEST.md5").write_text("\n".join(manifest) + "\n")
    with open(HERE / "files.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {len(manifest)} files, MANIFEST.md5, files.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
