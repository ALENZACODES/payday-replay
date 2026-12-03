"""Draws the original pixel sprites for Payday Replay as SVG files in docs/assets.

Every sprite is a hand placed character grid. One character is one pixel.
"""
import pathlib

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs" / "assets"

PALETTE = {
    "K": "#070A14", "W": "#F7EFD6", "G": "#F9DC89", "O": "#D9A441",
    "P": "#B6A4FF", "V": "#7C68D9", "R": "#72E0B4", "D": "#FF8994",
    "S": "#425475", "B": "#1B2338", "N": "#2E3B5C",
}

SPRITES = {
    "ghost": """
....KKKKKK....
..KKPPPPPPKK..
.KPPPPPPPPPPK.
.KPPWWPPWWPPK.
KPPPWKPPWKPPPK
KPPPWKPPWKPPPK
KPPPPPPPPPPPPK
KPPPPPDDPPPPPK
KPPPPPPPPPPPPK
KPPPPPPPPPPPPK
KPPVPPPPPPVPPK
KPVVPPVVPPVVPK
KVK.KVKKVK.KVK
.K...K..K...K.
""",
    "coin": """
...KKKKKK...
..KGGGGGGK..
.KGGWWGGGOK.
KGGWGGKKGGOK
KGGWGKGGGGOK
KGGGGKKKGGOK
KGGGGGGKGGOK
KGGGGKKKGGOK
KGGGGGKGGGOK
.KGGGGGGGOK.
..KOOOOOOK..
...KKKKKK...
""",
    "disk": """
KKKKKKKKKKKK.
KSSWWWWWWSSK.
KSSWWWWKWSSKK
KSSWWWWKWSSSK
KSSWWWWWWSSSK
KSSSSSSSSSSSK
KSSSSSSSSSSSK
KSWWWWWWWWWSK
KSWRRRRRRRWSK
KSWWWWWWWWWSK
KSWRRRRRWWWSK
KSWWWWWWWWWSK
KKKKKKKKKKKKK
""",
    "rewind": """
.....K....K...
....KG...KG...
...KGG..KGG...
..KGGG.KGGG...
.KGGGGKGGGG...
..KGGG.KGGG...
...KGG..KGG...
....KG...KG...
.....K....K...
""",
    "player": """
....KKKK....
...KRRRRK...
...KWKWKK...
...KWWWWK...
....KWWK....
..KKSSSSKK..
.KWKSSSSKWK.
.KWKSSSSKWK.
...KSSSSK...
...KNKKNK...
...KNK.KNK..
..KKK..KKK..
""",
}


def svg(rows, px=4):
    rows = [r for r in rows.strip("\n").splitlines()]
    w, h = max(len(r) for r in rows), len(rows)
    rects = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in PALETTE:
                rects.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{PALETTE[ch]}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w * px}" height="{h * px}" shape-rendering="crispEdges">'
            + "".join(rects) + "</svg>\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in SPRITES.items():
        (OUT / f"{name}.svg").write_text(svg(rows))
    (OUT / "favicon.svg").write_text(svg(SPRITES["ghost"], 2))
    print("wrote", ", ".join(sorted(SPRITES)), "and favicon")


if __name__ == "__main__":
    main()
