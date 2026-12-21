"""QR codes for the slides: img/qr/<name>.svg, dark modules on the deck's light ink colour.
Usage: python3 generated/slides/tools/make_qr.py  (needs: pip install segno)"""
import segno

OUT = "generated/slides/img/qr/"
CODES = {
    "inertial-hsm": "https://tches.iacr.org/index.php/TCHES/article/view/9290",
    "yanartas": "https://ashen.yasec.de/yanartas/",
    "yanartas-warp": "https://git.yasec.de/yasec/yanartas-warp",
}

if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    for name, url in CODES.items():
        segno.make(url, error="m").save(OUT + name + ".svg", scale=10, border=2, dark="#15111d", light="#f1ecf8",
                                         xmldecl=False, svgclass=None, lineclass=None)
        print(name, url)
