#!/usr/bin/env python3
"""Genera los banners animados del perfil de GitHub (tema oscuro y claro).

Uso, desde la raíz del repo:
    pip install -r scripts/banner/requirements.txt
    python scripts/banner/generate.py

Escenas del panel izquierdo (cada una es un mapa de puntos de 1 bit):
    0. Tu foto (assets/source/portrait.png); si no existe, el monograma "AD_".
    1. λ       -> AWS Lambda / serverless (resalta la fila "cloud")
    2. Nube    -> CloudShop
    3. { }     -> Refactor
    (Opcional) assets/source/frog.png agrega una escena extra para Habuu.
Los puntos viajan de una escena a la siguiente con transporte óptimo,
así cada punto recorre la distancia más corta posible.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets" / "source"
ASSETS = ROOT / "assets"

# ── Lienzo ────────────────────────────────────────────────────────────────
W, H = 1180, 610
GRID_W, GRID_H = 300, 340          # resolución del mapa de puntos
MAP_X, MAP_Y = 94, 152             # esquina del mapa dentro del SVG
FRAME = (35, 88, 418, 472)         # x, y, w, h del panel izquierdo
TRAVELLERS = 900                   # puntos que viajan entre escenas
MAX_POINTS = 14_000                # tope de puntos por escena (peso del SVG)
FIRST_HOLD = 3.4
HOLD = 3.6
MOVE = 1.4
SEED = 20245274

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

YAML_ROWS: list[tuple[int, str, str, str | None]] = [
    # (sangría, clave, valor, escena que resalta la fila)
    (0, "profile", "", "whoami"),
    (1, "name", "Alejandro Durón", None),
    (1, "role", "Fullstack Developer", None),
    (1, "origin", "San Salvador, El Salvador", None),
    (1, "study", "Ingeniería de Software · ESEN", None),
    (1, "focus", "APIs REST · Cloud · Arquitectura", None),
    (1, "timezone", "UTC-6", None),
    (0, "stack", "", None),
    (1, "backend", "NestJS · Laravel · Node.js", None),
    (1, "frontend", "React · Next.js · Flutter", None),
    (1, "data", "PostgreSQL · Supabase · DynamoDB", None),
    (1, "cloud", "AWS · Lambda · Terraform · Docker", "lambda"),
    (0, "projects", "", None),
    (1, "strata", "API agroindustrial · NestJS", "strata"),
    (1, "cloudshop", "E-commerce serverless · AWS", "cloudshop"),
    (1, "refactor", "9 patrones de diseño · Laravel", "refactor"),
    (1, "habuu", "Hábitos con una rana · Flutter", "habuu"),
]

THEMES = {
    "dark": {
        "bg": "#09090D", "panel": "#0F0F14", "panel2": "#14141B", "line": "#2A2A36",
        "muted": "#7F7F90", "text": "#ECECF1", "dots": "#FF2D3F", "chrome": "#FF8A94",
        "key": "#FF5A68", "hl": "#FF2D3F", "shadow": "#000000",
    },
    "light": {
        "bg": "#F7F3F3", "panel": "#FFFFFF", "panel2": "#FBF6F6", "line": "#EBD5D7",
        "muted": "#8E7A7D", "text": "#221417", "dots": "#D0021B", "chrome": "#A3121F",
        "key": "#D0021B", "hl": "#D0021B", "shadow": "#C9A9AD",
    },
}


@dataclass
class Scene:
    key: str
    label: str
    by_theme: dict[str, np.ndarray]  # tema -> puntos (n, 2) en coordenadas del SVG
    points: np.ndarray | None = None


# ── Mapas de tinta (0 = vacío, 1 = denso) ────────────────────────────────
def font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
                 "Menlo.ttc", "consolab.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def shade(mask: Image.Image, low: float = 0.30, high: float = 0.78) -> np.ndarray:
    """Convierte una silueta en tinta con luz desde arriba a la izquierda."""
    m = np.asarray(mask.filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float32) / 255
    yy, xx = np.mgrid[0:GRID_H, 0:GRID_W]
    light = 1 - (xx / GRID_W * 0.45 + yy / GRID_H * 0.55)
    # Borde más brillante para que la forma se lea bien
    edge = np.asarray(mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5)),
                      dtype=np.float32) / 255
    ink = m * (low + (high - low) * light)
    return np.clip(np.maximum(ink, edge * 0.95), 0, 1)


def caption(ink: np.ndarray, text: str, y: float = 288, size: int = 30) -> np.ndarray:
    """Etiqueta pequeña con relleno plano (el contorno la empasta a este tamaño)."""
    img = Image.new("L", (GRID_W, GRID_H), 0)
    ImageDraw.Draw(img).text((GRID_W / 2, y), text, font=font(size), fill=255, anchor="mm")
    return np.maximum(ink, np.asarray(img, dtype=np.float32) / 255 * 0.85)


def ink_monogram() -> np.ndarray:
    img = Image.new("L", (GRID_W, GRID_H), 0)
    d = ImageDraw.Draw(img)
    f = font(150)
    d.text((GRID_W / 2 - 10, GRID_H / 2 - 18), "AD", font=f, fill=255, anchor="mm")
    d.rectangle((222, 236, 266, 252), fill=255)  # cursor "_"
    return caption(shade(img), "fullstack", 292)


def ink_portrait(path: Path) -> dict[str, np.ndarray]:
    """Foto recortada (PNG con fondo transparente) -> tinta para cada tema."""
    src = Image.open(path).convert("RGBA")
    w, h = src.size
    cw = min(w, int(h * GRID_W / GRID_H))
    left = (w - cw) // 2
    crop = src.crop((left, 0, left + cw, h)).resize((GRID_W, GRID_H), Image.Resampling.LANCZOS)
    alpha_img = crop.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1))
    m = np.asarray(alpha_img, dtype=np.float32) / 255
    g = ImageOps.autocontrast(ImageOps.grayscale(crop.convert("RGB")), cutoff=1)
    g = g.filter(ImageFilter.UnsharpMask(radius=2, percent=170, threshold=1))
    lum = np.asarray(g, dtype=np.float32) / 255
    # Contorno fino de la silueta para que el pelo oscuro no se pierda en el tema oscuro
    rim = np.asarray(alpha_img.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3)),
                     dtype=np.float32) / 255
    # En el tema claro la chaqueta oscura acapararía los puntos: se aligera hacia abajo.
    yy = np.linspace(0, 1, GRID_H, dtype=np.float32)[:, None]
    body_fade = np.clip(1 - (yy - 0.6) * 1.4, 0.4, 1)
    return {"dark": np.clip(np.maximum(lum ** 1.15 * m, rim * 0.55), 0, 1),
            "light": np.clip((1 - lum) ** 1.4 * m * body_fade, 0, 1)}


def ink_lambda() -> np.ndarray:
    """Concepto serverless: una λ grande con la etiqueta 'serverless'."""
    img = Image.new("L", (GRID_W, GRID_H), 0)
    d = ImageDraw.Draw(img)
    d.text((GRID_W / 2, 128), "λ", font=font(240), fill=255, anchor="mm")
    return caption(shade(img), "serverless", 288)


def ink_cloud() -> np.ndarray:
    big = 4
    img = Image.new("L", (GRID_W * big, GRID_H * big), 0)
    d = ImageDraw.Draw(img)
    s = lambda *v: [c * big for c in v]  # noqa: E731
    for box in ((30, 140, 130, 240), (85, 85, 205, 205), (160, 120, 270, 230)):
        d.ellipse(s(*box), fill=255)
    d.rounded_rectangle(s(30, 175, 270, 245), radius=35 * big, fill=255)
    # flecha de subida (hueco)
    d.polygon(s(150, 125, 112, 168, 136, 168, 136, 215, 164, 215, 164, 168, 188, 168), fill=0)
    # "servidores" debajo
    for i, y in enumerate((262, 292)):
        d.rounded_rectangle(s(70, y, 230, y + 22), radius=6 * big, fill=255)
        d.ellipse(s(84, y + 7, 92, y + 15), fill=0)
        d.rectangle(s(150 - i * 20, y + 9, 214, y + 13), fill=0)
    return shade(img.resize((GRID_W, GRID_H), Image.Resampling.LANCZOS))


def ink_braces() -> np.ndarray:
    img = Image.new("L", (GRID_W, GRID_H), 0)
    d = ImageDraw.Draw(img)
    d.text((GRID_W / 2, GRID_H / 2 - 20), "{ }", font=font(170), fill=255, anchor="mm")
    return caption(shade(img), "refactor()", 288)


def ink_image(path: Path) -> np.ndarray:
    src = Image.open(path).convert("RGBA")
    src.thumbnail((GRID_W - 20, GRID_H - 40), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (GRID_W, GRID_H), (0, 0, 0, 0))
    canvas.alpha_composite(src, ((GRID_W - src.width) // 2, (GRID_H - src.height) // 2))
    alpha = np.asarray(canvas.getchannel("A"), dtype=np.float32) / 255
    gray = ImageOps.grayscale(canvas.convert("RGB")).filter(ImageFilter.MinFilter(3))  # engrosa contornos
    lum = np.asarray(gray, dtype=np.float32) / 255
    lum = np.clip((lum - 0.35) / 0.6, 0, 1) ** 1.3   # contornos y ojos quedan vacíos
    return np.clip(lum * alpha * 0.8, 0, 1)


# ── Tramado y puntos ──────────────────────────────────────────────────────
def dither(ink: np.ndarray) -> np.ndarray:
    """Floyd–Steinberg serpenteante de 1 bit. True = punto encendido."""
    noise = np.random.default_rng(SEED).normal(0, 0.05, ink.shape).astype(np.float32)
    work = np.where(ink > 0.02, ink + noise, ink).astype(np.float32)  # rompe franjas en zonas planas
    out = np.zeros(work.shape, dtype=bool)
    h, w = work.shape
    for y in range(h):
        rev = y % 2 == 1
        xs = range(w - 1, -1, -1) if rev else range(w)
        step = -1 if rev else 1
        for x in xs:
            on = work[y, x] >= 0.5
            out[y, x] = on
            err = work[y, x] - (1.0 if on else 0.0)
            if 0 <= x + step < w:
                work[y, x + step] += err * 7 / 16
            if y + 1 < h:
                if 0 <= x - step < w:
                    work[y + 1, x - step] += err * 3 / 16
                work[y + 1, x] += err * 5 / 16
                if 0 <= x + step < w:
                    work[y + 1, x + step] += err / 16
    return out


def to_points(ink: np.ndarray) -> np.ndarray:
    """Tramado completo; si hay demasiados puntos se baja la densidad (no se recorta al azar)."""
    for _ in range(4):
        bits = dither(ink)
        count = int(bits.sum())
        if count <= MAX_POINTS:
            break
        ink = ink * (MAX_POINTS / count) * 0.97
    ys, xs = np.nonzero(bits)
    return np.column_stack((MAP_X + xs, MAP_Y + ys)).astype(np.float32)


def build_scenes(rng: np.random.Generator) -> list[Scene]:
    portrait = SOURCE / "portrait.png"
    first = ink_portrait(portrait) if portrait.exists() else ink_monogram()
    inks = [
        ("whoami", "whoami", first),
        ("lambda", "lambda · serverless", ink_lambda()),
        ("cloudshop", "cloudshop · aws", ink_cloud()),
        ("refactor", "refactor · patterns", ink_braces()),
    ]
    frog = SOURCE / "frog.png"
    if frog.exists():
        inks.append(("habuu", "habuu · flutter", ink_image(frog)))
    scenes = []
    for k, label, ink in inks:
        per = ink if isinstance(ink, dict) else {"dark": ink, "light": ink}
        cache: dict[int, np.ndarray] = {}
        by_theme = {th: cache.setdefault(id(per[th]), to_points(per[th])) for th in THEMES}
        scenes.append(Scene(k, label, by_theme))
    return scenes


# ── SVG ───────────────────────────────────────────────────────────────────
def fmt(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def ft(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".")


def run_path(points: np.ndarray) -> str:
    """Une puntos contiguos de la misma fila en trazos horizontales."""
    pix = sorted({(int(x), int(y)) for x, y in np.rint(points)}, key=lambda p: (p[1], p[0]))
    out, i = [], 0
    while i < len(pix):
        x0, y = pix[i]
        x1 = x0
        i += 1
        while i < len(pix) and pix[i][1] == y and pix[i][0] == x1 + 1:
            x1 = pix[i][0]
            i += 1
        out.append(f"M{x0} {y}h{x1 - x0 + 1}")
    return "".join(out)


def opacity_track(spans: list[tuple[float, float]], total: float, on: str = "1",
                  fade: float = 0.0) -> tuple[str, str]:
    """keyTimes/values (lineales) para que una capa sea visible solo en ciertos tramos."""
    eps = 0.002
    pts: list[tuple[float, str]] = []
    for a, b in spans:
        if a > 0:
            pts.append((a - eps, "0"))
        pts.append((a, on))
        if b < total:
            pts += [(b, on), (min(b + max(fade, eps), total), "0")]
    pts.sort(key=lambda k: k[0])
    if pts[0][0] > 0:
        pts.insert(0, (0.0, "0"))
    if pts[-1][0] < total:
        pts.append((total, "0"))
    clean: list[tuple[float, str]] = []
    for tm, v in pts:
        if clean and tm <= clean[-1][0]:
            tm = clean[-1][0] + 1e-4
        clean.append((tm, v))
    clean[-1] = (total, clean[-1][1])
    return ";".join(ft(tm / total) for tm, _ in clean), ";".join(v for _, v in clean)


def render(theme: str, scenes: list[Scene], rng: np.random.Generator) -> str:
    t = THEMES[theme]
    for sc in scenes:
        sc.points = sc.by_theme[theme]
    n = TRAVELLERS
    # Recorrido de los viajeros: escena 0 -> 1 -> ... -> 0
    frames = [scenes[0].points[rng.choice(len(scenes[0].points), n, replace=False)]]
    for sc in scenes[1:]:
        target = sc.points[rng.choice(len(sc.points), n, replace=len(sc.points) < n)]
        r, c = linear_sum_assignment(cdist(frames[-1], target, "sqeuclidean"))
        ordered = np.empty_like(target)
        ordered[r] = target[c]
        frames.append(ordered)

    # Línea de tiempo: llegada/salida de cada escena
    arrive, leave = [0.0], [FIRST_HOLD]
    for _ in scenes[1:]:
        arrive.append(leave[-1] + MOVE)
        leave.append(arrive[-1] + HOLD)
    total = leave[-1] + MOVE
    times, poses = [], []
    for i in range(len(scenes)):
        times += [arrive[i], leave[i]]
        poses += [frames[i], frames[i]]
    times.append(total)
    poses.append(frames[0])
    key_times = ";".join(ft(v / total) for v in times)
    splines = ";".join(["0.7 0 0.3 1"] * (len(times) - 1))
    dur = ft(total)

    def anim_opacity(spans, on="1", fade=0.0):
        kt, vals = opacity_track(spans, total, on, fade)
        return (f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" '
                f'keyTimes="{kt}" values="{vals}"/>')

    fx, fy, fw, fh = FRAME
    p: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-labelledby="title desc">',
        '<title id="title">Alejandro Durón — Fullstack Developer</title>',
        '<desc id="desc">Terminal animada con un mapa de puntos que se transforma en los '
        'proyectos Strata, CloudShop, Refactor y Habuu, junto a un perfil en YAML.</desc>',
        "<defs>",
        f'<filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="10" '
        f'stdDeviation="14" flood-color="{t["shadow"]}" flood-opacity=".35"/></filter>',
        f'<clipPath id="clip"><rect x="{fx + 14}" y="{fy + 36}" width="{fw - 28}" height="{fh - 72}"/></clipPath>',
        f'<linearGradient id="scan" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="{t["dots"]}" '
        f'stop-opacity="0"/><stop offset="1" stop-color="{t["dots"]}" stop-opacity=".09"/></linearGradient>',
        "</defs>",
        f'<rect width="{W}" height="{H}" rx="18" fill="{t["bg"]}"/>',
        f'<rect x="13" y="13" width="1154" height="584" rx="13" fill="{t["panel"]}" stroke="{t["line"]}" filter="url(#sh)"/>',
        f'<path d="M13 62H1167" stroke="{t["line"]}"/>',
        '<circle cx="38" cy="38" r="6" fill="#FF5F57"/><circle cx="59" cy="38" r="6" fill="#FEBC2E"/>'
        '<circle cx="80" cy="38" r="6" fill="#28C840"/>',
        f'<text x="590" y="43" text-anchor="middle" fill="{t["muted"]}" font-family="{MONO}" font-size="13">'
        "alejandro@esen: ~/perfil — nvim profile.yml</text>",
        # Panel izquierdo
        f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="6" fill="{t["panel2"]}" stroke="{t["line"]}"/>',
        f'<path d="M{fx} {fy + 36}H{fx + fw}M{fx} {fy + fh - 36}H{fx + fw}" stroke="{t["line"]}"/>',
        f'<text x="{fx + 14}" y="{fy + 23}" fill="{t["chrome"]}" font-family="{MONO}" font-size="13" '
        'font-weight="700" letter-spacing="1.2">DOT.MAP</text>',
        f'<text x="{fx + fw - 14}" y="{fy + 23}" text-anchor="end" fill="{t["muted"]}" font-family="{MONO}" '
        f'font-size="11">{GRID_W}×{GRID_H} · 1-BIT · FS</text>',
        f'<g clip-path="url(#clip)" shape-rendering="crispEdges">',
    ]

    # Capas fijas de cada escena (aparecen al llegar, se desvanecen al salir)
    for i, sc in enumerate(scenes):
        spans = [(arrive[i], leave[i])]
        if i == 0:
            spans.append((total, total))
        p.append(f'<path d="{run_path(sc.points)}" fill="none" stroke="{t["dots"]}" stroke-width="1" opacity="0">'
                 f'{anim_opacity(spans, ".95", fade=0.45)}</path>')

    # Viajeros: solo visibles durante los traslados
    moving = [(leave[i], (arrive[i + 1] if i + 1 < len(scenes) else total)) for i in range(len(scenes))]
    trav_kt, trav_vals = opacity_track(moving, total)
    for i in range(n):
        vals = ";".join(f"{fmt(f[i, 0])} {fmt(f[i, 1])}" for f in poses)
        p.append(
            f'<rect width="1.4" height="1.4" fill="{t["dots"]}" opacity="0">'
            f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" repeatCount="indefinite" '
            f'calcMode="spline" keyTimes="{key_times}" keySplines="{splines}" values="{vals}"/>'
            f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" '
            f'keyTimes="{trav_kt}" values="{trav_vals}"/></rect>'
        )

    # Barrido tipo escáner
    p.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="30" fill="url(#scan)">'
             f'<animateTransform attributeName="transform" type="translate" dur="4.5s" repeatCount="indefinite" '
             f'values="0 0;0 {fh}"/></rect>')
    p.append("</g>")
    # Esquinas del visor
    x0, y0, x1, y1 = fx + 14, fy + 52, fx + fw - 14, fy + fh - 52
    p.append(f'<path d="M{x0} {y0}h12M{x0} {y0}v12M{x1} {y0}h-12M{x1} {y0}v12M{x0} {y1}h12M{x0} {y1}v-12'
             f'M{x1} {y1}h-12M{x1} {y1}v-12" fill="none" stroke="{t["chrome"]}" opacity=".6"/>')
    # Etiqueta de escena (cambia con cada forma)
    for i, sc in enumerate(scenes):
        spans = [(arrive[i] - (MOVE if i else 0), leave[i])]
        if i == 0:
            spans.append((total - MOVE, total))
        p.append(f'<text x="{fx + 14}" y="{fy + fh - 13}" fill="{t["muted"]}" font-family="{MONO}" font-size="11" '
                 f'opacity="0">SCENE {i + 1:02d}/{len(scenes):02d} · <tspan fill="{t["chrome"]}">{html.escape(sc.label)}'
                 f'</tspan> · PTS {len(sc.points):05d}{anim_opacity(spans)}</text>')

    # Panel derecho: editor YAML
    px, py, pw, ph = 474, 88, 672, 472
    handle = "@AlejandroDuron"
    pill_w = len(handle) * 8.2 + 26
    p += [
        f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="6" fill="{t["panel2"]}" stroke="{t["line"]}"/>',
        f'<path d="M{px} {py + 36}H{px + pw}" stroke="{t["line"]}"/>',
        f'<text x="{px + 16}" y="{py + 23}" fill="{t["chrome"]}" font-family="{MONO}" font-size="13" '
        'font-weight="700">profile.yml <tspan fill="' + t["muted"] + '" font-weight="400" font-size="11">[YAML]</tspan></text>',
        f'<rect x="{px + pw - 18 - pill_w}" y="{py + 6}" width="{fmt(pill_w)}" height="24" rx="12" '
        f'fill="{t["chrome"]}" fill-opacity=".14" stroke="{t["chrome"]}"/>',
        f'<text x="{fmt(px + pw - 18 - pill_w / 2)}" y="{py + 23}" text-anchor="middle" fill="{t["chrome"]}" '
        f'font-family="{MONO}" font-size="13" font-weight="700">{handle}</text>',
    ]
    idx_of = {sc.key: i for i, sc in enumerate(scenes)}
    y = 148.0
    for ln, (indent, key, value, scene_key) in enumerate(YAML_ROWS, 1):
        if scene_key in idx_of:
            i = idx_of[scene_key]
            spans = [(arrive[i], leave[i])] + ([(total, total)] if i == 0 else [])
            p.append(f'<rect x="{px + 1}" y="{fmt(y - 15)}" width="{pw - 2}" height="21" fill="{t["hl"]}" '
                     f'opacity="0">{anim_opacity(spans, ".14", fade=0.4)}</rect>')
            p.append(f'<rect x="{px + 1}" y="{fmt(y - 15)}" width="3" height="21" fill="{t["hl"]}" '
                     f'opacity="0">{anim_opacity(spans, "1", fade=0.4)}</rect>')
        p.append(f'<text x="{px + 32}" y="{fmt(y)}" text-anchor="end" fill="{t["muted"]}" opacity=".5" '
                 f'font-family="{MONO}" font-size="13">{ln}</text>')
        if indent == 0:
            body = f'<tspan fill="{t["chrome"]}" font-weight="700">{html.escape(key)}:</tspan>'
        else:
            body = (f'<tspan fill="{t["key"]}">{html.escape(key)}: </tspan>'
                    f'<tspan fill="{t["text"]}">{html.escape(value)}</tspan>')
        x = px + 51 + indent * 17
        p.append(f'<text x="{x}" y="{fmt(y)}" font-family="{MONO}" font-size="13">{body}</text>')
        y += 21.5
    last = YAML_ROWS[-1]
    cursor_x = px + 51 + 17 + (len(last[1]) + 2 + len(last[2])) * 7.85 + 4
    p += [
        f'<rect x="{fmt(cursor_x)}" y="{fmt(y - 21.5 - 12)}" width="8" height="16" fill="{t["dots"]}">'
        '<animate attributeName="opacity" dur="1.1s" repeatCount="indefinite" calcMode="discrete" '
        'values="1;0" keyTimes="0;.5"/></rect>',
        # Barra de estado
        f'<path d="M{px} {py + ph - 34}H{px + pw}" stroke="{t["line"]}"/>',
        f'<rect x="{px + 10}" y="{py + ph - 27}" width="72" height="20" rx="3" fill="{t["dots"]}"/>',
        f'<text x="{px + 46}" y="{py + ph - 13}" text-anchor="middle" fill="{t["bg"]}" font-family="{MONO}" '
        'font-size="11" font-weight="700">NORMAL</text>',
        f'<text x="{px + 94}" y="{py + ph - 13}" fill="{t["text"]}" font-family="{MONO}" font-size="12" '
        'font-weight="600">profile.yml</text>',
        f'<text x="{px + 270}" y="{py + ph - 13}" fill="{t["muted"]}" font-family="{MONO}" font-size="11">'
        "[utf-8] · unix</text>",
        f'<text x="{px + pw - 12}" y="{py + ph - 13}" text-anchor="end" fill="{t["muted"]}" font-family="{MONO}" '
        f'font-size="11">{len(YAML_ROWS)}L · 100% · {len(YAML_ROWS)}:{len(last[1]) + len(last[2]) + 5}</text>',
        "</svg>",
    ]
    return "".join(p)


def main() -> None:
    rng = np.random.default_rng(SEED)
    scenes = build_scenes(rng)
    for theme in THEMES:
        svg = render(theme, scenes, np.random.default_rng(SEED + 1))
        out = ASSETS / f"banner-{theme}.svg"
        out.write_text(svg, encoding="utf-8")
        print(f"{out.relative_to(ROOT)}: {out.stat().st_size / 1024:.0f} KiB")
    print("escenas:", ", ".join(f"{s.key} ({len(s.by_theme['dark'])} pts)" for s in scenes))


if __name__ == "__main__":
    main()
