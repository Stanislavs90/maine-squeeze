"""Draws a Maine Coon portrait as SVG.

Every value that reaches the markup comes from the tables below; unknown keys
fall back to a default, so user input is never written into the SVG.
"""
import math
import random

from django.utils.safestring import mark_safe

# base fur, darker fur, muzzle/chest, stripes?, white face and ruff?, background, hills
COATS = {
    "red_tabby":    ("#D9682B", "#9E3A10", "#F6CFA4", True,  False, "#A9D3CE", "#5F9C93"),
    "red_solid":    ("#C4501C", "#923209", "#DC7A41", False, False, "#F3D48B", "#C99B3F"),
    "red_white":    ("#E07A35", "#AF4814", "#FFF9F0", True,  True,  "#9CC3DD", "#5688A8"),
    "cream":        ("#EDBE8C", "#D0915A", "#FCEBD3", True,  False, "#B5A8DA", "#7566AE"),
    "brown_tabby":  ("#8E6B47", "#3D2A1B", "#DEC39A", True,  False, "#BFD6A3", "#729357"),
    "silver_tabby": ("#B4BABD", "#50585E", "#EDF0F0", True,  False, "#E8B4B0", "#B56F73"),
    "black":        ("#35343D", "#1E1D25", "#5A5866", False, False, "#F0C95C", "#C39226"),
    "blue":         ("#75849A", "#4F5D73", "#9AA7B8", False, False, "#F2C6A0", "#CC8E60"),
    "tortie":       ("#3A2C2A", "#241A19", "#C4672F", False, False, "#B9D8C6", "#6C9E86"),
    "tuxedo":       ("#302F37", "#1C1B22", "#FBFBF8", False, True,  "#D3A9CB", "#935F8B"),
    "white":        ("#F4F1EA", "#D3CCBE", "#FFFFFF", False, False, "#7FA7C9", "#466F94"),
}
EYES = {"green": "#8DB63C", "gold": "#F0B429", "copper": "#C96A1B", "blue": "#4D9BD6"}
OUTFITS = {"none", "bowtie", "bandana", "bell"}


def _fur(cx, cy, rx, ry, spikes, depth, seed, droop=0.0):
    """A closed ellipse with a shaggy edge."""
    rng = random.Random(seed)
    step = 2 * math.pi / spikes
    pt = lambda a, k=0: (cx + (rx + k) * math.cos(a), cy + (ry + k) * math.sin(a))
    x, y = pt(0)
    out = [f"M{x:.0f} {y:.0f}"]
    for i in range(spikes):
        a = i * step
        side = 1 if math.cos(a + step / 2) >= 0 else -1
        lean = side * droop * step
        tx, ty = pt(a + step * 0.5 + lean, depth * rng.uniform(0.65, 1.2))
        c1, c2 = pt(a + step * 0.2, depth * 0.45), pt(a + step * 0.85, depth * 0.3)
        ex, ey = pt(a + step)
        out.append(
            f"Q{c1[0]:.0f} {c1[1]:.0f} {tx:.0f} {ty:.0f}Q{c2[0]:.0f} {c2[1]:.0f} {ex:.0f} {ey:.0f}"
        )
    return "".join(out) + "Z"


def _mirror(markup):
    return f'{markup}<g transform="matrix(-1 0 0 1 400 0)">{markup}</g>'


def _pine(x, y, h, color):
    w = h * 0.3
    tiers = "".join(
        f"M{x:.0f} {y - h + h * t:.0f}L{x + w * s:.0f} {y - h + h * b:.0f}H{x - w * s:.0f}Z"
        for t, b, s in ((0, 0.42, 0.6), (0.22, 0.7, 0.82), (0.45, 1, 1))
    )
    return f'<path d="{tiers}" fill="{color}"/>'


HEAD = "M200 128C246 128 288 152 296 200C302 240 276 282 244 300Q200 322 156 300C124 282 98 240 104 200C112 152 154 128 200 128Z"


def portrait(coat="red_tabby", eyes="green", outfit="none", uid="cat"):
    base, dark, light, striped, white, bg, hills = COATS.get(coat, COATS["red_tabby"])
    iris = EYES.get(eyes, EYES["green"])
    outfit = outfit if outfit in OUTFITS else "none"
    tortie = coat == "tortie"
    ruff = light if white or striped or coat in ("black", "blue", "red_solid", "white") else base
    line = "#2A1A18"
    whisker = "#A79F92" if coat == "white" else "#fff"
    s = [
        '<svg class="portrait" viewBox="0 0 400 480" preserveAspectRatio="xMidYMin slice" '
        'aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg">',
        f'<clipPath id="{uid}h"><path d="{HEAD}"/></clipPath>',
        f'<rect width="400" height="480" fill="{bg}"/>',
        '<circle cx="312" cy="98" r="44" fill="#fff" opacity=".55"/>',
        f'<path d="M0 330Q90 262 200 306T400 282V480H0Z" fill="{hills}" opacity=".55"/>',
        "".join(_pine(x, y, h, hills) for x, y, h in
                ((26, 372, 150), (74, 380, 104), (338, 372, 112), (382, 384, 168))),
        f'<path d="M0 372Q200 340 400 376V480H0Z" fill="{hills}"/>',
        # tail, body, ruff
        f'<path d="{_fur(330, 430, 48, 104, 15, 20, 5)}" fill="{dark}"/>',
        f'<path d="{_fur(200, 452, 136, 142, 26, 22, 1, .5)}" fill="{base}"/>',
    ]
    if striped:
        s.append(_mirror(
            f'<path d="M72 396Q104 388 122 408M66 430Q100 420 118 442" '
            f'stroke="{dark}" stroke-width="11" stroke-linecap="round" fill="none"/>'))
    s.append(f'<path d="{_fur(200, 352, 122, 98, 24, 24, 2, .7)}" fill="{dark}" opacity=".45"/>')
    s.append(f'<path d="{_fur(200, 344, 116, 94, 22, 24, 3, .7)}" fill="{ruff}"/>')
    if tortie:
        s.append(f'<path d="{_fur(262, 404, 26, 62, 13, 14, 8, .6)}" fill="{light}"/>'
                 f'<path d="{_fur(160, 442, 22, 44, 11, 12, 9, .6)}" fill="{light}"/>')

    # ears: tall, wide-set, with lynx tips
    ear = (
        f'<path d="M112 200C94 146 92 92 104 46C136 70 166 104 184 146Z" fill="{base}"/>'
        f'<path d="M120 174C108 138 106 104 112 74C134 94 152 116 164 144Z" fill="#E9A79B"/>'
        f'<path d="M116 180Q112 132 128 104Q128 130 138 142Q138 122 146 114Q148 138 162 150L150 182Z" fill="{light}"/>'
        f'<path d="M96 62Q92 32 82 14Q100 22 106 32Q106 20 102 8Q118 24 118 58Z" fill="{dark}"/>'
    )
    s.append(_mirror(ear))
    # cheek fur, then head
    s.append(f'<path d="{_fur(200, 238, 104, 76, 20, 24, 4, .6)}" fill="{base}"/>')
    s.append(f'<path d="{HEAD}" fill="{base}"/><g clip-path="url(#{uid}h)">')
    if tortie:
        s.append(f'<path d="M200 120H310V250Q262 262 236 226Q206 214 208 176Q194 148 200 120Z" fill="{light}"/>'
                 f'<path d="M96 236Q132 236 146 270Q150 300 120 310H90Z" fill="{light}"/>')
    if white:
        s.append(f'<path d="M200 138Q212 190 232 222Q262 262 284 268L240 330H160L116 268Q138 262 168 222Q188 190 200 138Z" fill="{light}"/>')
    if striped:
        s.append(f'<g fill="none" stroke="{dark}" stroke-width="9" stroke-linecap="round">')
        if not white:
            s.append('<path d="M200 128V166"/>')
        s.append(_mirror('<path d="M150 180Q158 160 166 134M182 172Q186 150 184 128M104 214Q122 214 134 226M108 244Q124 240 138 250"/>') + "</g>")
    s.append("</g>")

    # eyes: large, slightly slanted
    pale = f'<ellipse cx="156" cy="213" rx="31" ry="25" transform="rotate(12 156 213)" fill="{light}" opacity="{".35" if coat in ("black", "blue", "tortie", "tuxedo") else ".75"}"/>'
    s.append(_mirror(
        pale +
        f'<path d="M130 206Q144 190 162 196Q178 202 182 224Q164 236 148 230Q134 224 130 206Z" fill="{iris}" stroke="{line}" stroke-width="5" stroke-linejoin="round"/>'
        f'<ellipse cx="157" cy="213" rx="8.5" ry="14" fill="{line}"/>'))
    s.append('<circle cx="161" cy="206" r="4.5" fill="#fff"/><circle cx="247" cy="206" r="4.5" fill="#fff"/>')

    # square muzzle, nose, mouth, whiskers
    muzzle = "#C4672F" if tortie else light
    s.append(f'<path d="M200 248C176 242 154 256 156 278C158 294 172 298 180 298Q184 314 200 314Q216 314 220 298C228 298 242 294 244 278C246 256 224 242 200 248Z" fill="{muzzle}"/>')
    nose = "#D77A6C" if coat not in ("black", "blue", "tortie", "tuxedo") else "#6B4B4E"
    s.append(f'<path d="M185 246Q200 240 215 246Q212 260 200 265Q188 260 185 246Z" fill="{nose}"/>')
    s.append(f'<path d="M200 265V276M200 276Q192 290 177 284M200 276Q208 290 223 284" stroke="{line}" stroke-width="4" stroke-linecap="round" fill="none"/>')
    s.append(_mirror('<path d="M160 270Q112 256 66 262M160 279Q112 278 70 292M164 288Q124 298 90 318" stroke="' + whisker + '" stroke-width="2.6" stroke-linecap="round" fill="none"/>'
                     f'<g fill="{line}" opacity=".55"><circle cx="172" cy="270" r="2"/><circle cx="168" cy="279" r="2"/><circle cx="178" cy="278" r="2"/></g>'))

    if outfit == "bowtie":
        s.append(_mirror('<path d="M200 352Q168 326 146 334Q138 356 146 378Q168 384 200 360Z" fill="#27408B"/><path d="M182 354L160 346M182 358L160 366" stroke="#182A60" stroke-width="4" stroke-linecap="round"/>')
                 + '<rect x="188" y="342" width="24" height="28" rx="8" fill="#182A60"/>')
    elif outfit == "bandana":
        s.append('<path d="M108 326Q200 372 292 326L286 346Q240 400 200 428Q160 400 114 346Z" fill="#A81E32"/>'
                 '<g fill="#fff"><circle cx="160" cy="366" r="5"/><circle cx="200" cy="372" r="5"/><circle cx="240" cy="366" r="5"/><circle cx="180" cy="390" r="5"/><circle cx="220" cy="390" r="5"/><circle cx="200" cy="409" r="5"/></g>')
    elif outfit == "bell":
        s.append('<path d="M116 330Q200 372 284 330" stroke="#1D6A62" stroke-width="15" stroke-linecap="round" fill="none"/>'
                 '<circle cx="200" cy="370" r="17" fill="#F2C230" stroke="#9A7410" stroke-width="3"/><path d="M187 368H213M200 374V384" stroke="#9A7410" stroke-width="3.5"/>')
    s.append("</svg>")
    return mark_safe("".join(s))
