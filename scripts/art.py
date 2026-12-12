"""Desenha os SVGs animados do README em assets/ a partir de data/metrics.json.

Uso: python scripts/art.py

Cada ponto da galáxia é um repositório; os verdes receberam push nos últimos 30 dias.
As animações são CSS dentro do próprio SVG e respeitam "reduzir movimento": sem animação,
a imagem continua completa.
"""

import json
import math
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
INDIGO, VIOLET, SOFT, LILAC, GREEN = "#4f6cf7", "#7c3aed", "#7c95ff", "#b794ff", "#34d399"
TEXT, MUTED = "#f3f5fa", "#a3abc2"
LANGUAGE_COLORS = {
    "TypeScript": "#4f8ff7", "Python": "#ffd166", "JavaScript": "#f59e6c", "HTML": "#ef6a5a",
    "PHP": "#a78bfa", "Outras": "#5b6480",
}

BASE_CSS = """
    @keyframes spin { to { transform: rotate(360deg) } }
    @keyframes pulse { 0% { transform: scale(1); opacity: .7 } 70%, 100% { transform: scale(4.2); opacity: 0 } }
    @keyframes pop { from { transform: scale(0) } }
    @keyframes rise { from { transform: translateY(14px); opacity: 0 } }
    @keyframes travel { 0% { offset-distance: 0%; opacity: 0 } 8%, 92% { opacity: 1 } 100% { offset-distance: 100%; opacity: 0 } }
    .spin { animation: spin 160s linear infinite }
    .rise { animation: rise .8s cubic-bezier(.2,.7,.2,1) backwards }
    .dot { transform-box: fill-box; transform-origin: center; animation: pop .6s cubic-bezier(.2,.7,.2,1) backwards }
    .ring { transform-box: fill-box; transform-origin: center; opacity: 0; animation: pulse 3.6s ease-out infinite }
    .packet { opacity: 0; animation: travel 4s cubic-bezier(.45,0,.55,1) infinite }"""
REDUCED_CSS = """
    @media (prefers-reduced-motion: reduce) { * { animation: none !important } }"""

ROLL_CSS = """
    @keyframes roll { from { transform: translateY(var(--from)) } }
    .roll { animation: roll 1.8s cubic-bezier(.2,.8,.2,1) backwards }"""


def n(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def thousands(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def text(x, y, content, size, *, fill=TEXT, weight=400, anchor="start", family=SANS, extra="") -> str:
    return (f'<text x="{n(x)}" y="{n(y)}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{" " + extra if extra else ""}>{escape(content)}</text>')


def document(width, height, title, desc, body, *, css="", defs="", radius=22) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">
  <title id="t">{escape(title)}</title>
  <desc id="d">{escape(desc)}</desc>
  <style>{BASE_CSS}{css}{REDUCED_CSS}
  </style>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#121624"/><stop offset="1" stop-color="#0b0d14"/></linearGradient>
    <radialGradient id="glowA"><stop offset="0" stop-color="{INDIGO}" stop-opacity=".42"/><stop offset="1" stop-color="{INDIGO}" stop-opacity="0"/></radialGradient>
    <radialGradient id="glowB"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".42"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
    <linearGradient id="tile" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{INDIGO}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>
    <clipPath id="frame"><rect width="{width}" height="{height}" rx="{radius}"/></clipPath>{defs}
  </defs>
  <g clip-path="url(#frame)">
    <rect width="{width}" height="{height}" fill="url(#bg)"/>
{body}
  </g>
  <rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="{radius - .5}" fill="none" stroke="#fff" stroke-opacity=".09"/>
</svg>
"""


def galaxy(cx, cy, total, active, spacing, color, *, dot=3.6, reverse=False, delay=0.0) -> str:
    """Um ponto por repositório em espiral de girassol, com os ativos no centro."""
    golden = math.pi * (3 - math.sqrt(5))
    points = [(spacing * math.sqrt(i + .5) * math.cos(i * golden), spacing * math.sqrt(i + .5) * math.sin(i * golden))
              for i in range(total)]
    threads = "".join(f"M{n(points[i][0])} {n(points[i][1])}L{n(points[i + step][0])} {n(points[i + step][1])}"
                      for step in (8, 13) for i in range(total - step))
    dots = []
    for i, (x, y) in enumerate(points):
        wait = delay + i * .012
        if i < active:
            dots.append(f'<circle class="ring" cx="{n(x)}" cy="{n(y)}" r="{dot}" fill="{GREEN}" style="animation-delay:{(i * 1.37) % 3.6:.2f}s"/>')
            dots.append(f'<circle class="dot" cx="{n(x)}" cy="{n(y)}" r="{dot * 1.25:.1f}" fill="{GREEN}" style="animation-delay:{wait:.2f}s"/>')
        else:
            opacity = 1 - .6 * i / total
            dots.append(f'<circle class="dot" cx="{n(x)}" cy="{n(y)}" r="{dot}" fill="{color}" fill-opacity="{opacity:.2f}" style="animation-delay:{wait:.2f}s"/>')
    direction = ' style="animation-direction:reverse"' if reverse else ""
    return (f'<g transform="translate({n(cx)} {n(cy)})"><g class="spin"{direction}>'
            f'<path d="{threads}" fill="none" stroke="{color}" stroke-opacity=".2" stroke-width="1"/>{"".join(dots)}</g></g>')


def packets(path: str, count: int, duration: float, color: str, radius=4.5) -> str:
    return "".join(
        f'<circle class="packet" r="{radius}" fill="{color}" style="offset-path:path(\'{path}\');'
        f'animation-duration:{duration}s;animation-delay:{duration * i / count:.2f}s"/>' for i in range(count))


def typing(x, y, phrases: list[str], size: int) -> tuple[str, str, str]:
    """Frases que se digitam e se apagam em ciclo. Retorna (css, defs, corpo)."""
    char, cycle, share = size * .6, 5 * len(phrases), 100 / len(phrases)
    css, defs, body = "", "", ""
    for i, phrase in enumerate(phrases):
        width, steps = len(phrase) * char, len(phrase)
        start = i * share
        a, b, c, d = (start + share * k for k in (.04, .36, .84, .97))
        css += f"""
    @keyframes type{i} {{ 0%, {a:.2f}% {{ transform: translateX({-width:.1f}px); animation-timing-function: steps({steps}) }} {b:.2f}%, {c:.2f}% {{ transform: translateX(0); animation-timing-function: steps({steps}) }} {d:.2f}%, 100% {{ transform: translateX({-width:.1f}px) }} }}
    @keyframes show{i} {{ 0%, {start:.2f}% {{ opacity: 0 }} {start + .01:.2f}%, {start + share - .02:.2f}% {{ opacity: 1 }} {min(start + share, 100):.2f}%, 100% {{ opacity: 0 }} }}
    .type{i} {{ animation: type{i} {cycle}s infinite }} .show{i} {{ opacity: {1 if i == 0 else 0}; animation: show{i} {cycle}s step-end infinite }}"""
        defs += (f'\n    <clipPath id="type{i}"><rect class="type{i}" x="{n(x)}" y="{n(y - size * 1.1)}" '
                 f'width="{n(width)}" height="{n(size * 1.6)}"/></clipPath>')
        line = text(x, y, phrase, size, fill="#dfe5ff", family=MONO, extra=f'textLength="{n(width)}" lengthAdjust="spacingAndGlyphs"')
        body += (f'<g class="show{i}"><g clip-path="url(#type{i})">{line}</g>'
                 f'<rect class="type{i}" x="{n(x + width + 5)}" y="{n(y - size * .86)}" width="{n(size * .5)}" height="{n(size * 1.1)}" rx="1.5" fill="{GREEN}"/></g>')
    return css, defs, body


def hero(metrics: dict, mobile: bool) -> str:
    personal, org = metrics["personal"], metrics["org"]
    total, active = personal["total"] + org["total"], personal["active"] + org["active"]
    phrases = ["da API ao deploy", "automatizo o que é repetitivo", f"{active} repositórios ativos agora"]
    if mobile:
        width, height, left = 720, 1010, 48
        name_y, name_size, role_y, role_size, type_y, type_size = 128, 88, 188, 30, 320, 30
        a, b, spacing, dot, label = (236, 578), (524, 742), 19, 4.6, 27
        roles = ["Desenvolvedor full-stack com foco em", "backend, fundador da HyppeSocial"]
    else:
        width, height, left = 1280, 560, 64
        name_y, name_size, role_y, role_size, type_y, type_size = 214, 84, 272, 27, 396, 26
        a, b, spacing, dot, label = (900, 226), (1128, 366), 17, 4, 21
        roles = ["Desenvolvedor full-stack com foco em", "backend, fundador da HyppeSocial"]
    css, defs, typed = typing(left + 34, type_y, phrases, type_size)
    ra, rb = spacing * math.sqrt(personal["total"]), spacing * math.sqrt(org["total"])
    link = f"M{a[0]} {a[1]}Q{n((a[0] + b[0]) / 2 + 40)} {n((a[1] + b[1]) / 2 - 70)} {b[0]} {b[1]}"
    back = f"M{b[0]} {b[1]}Q{n((a[0] + b[0]) / 2 - 40)} {n((a[1] + b[1]) / 2 + 70)} {a[0]} {a[1]}"
    legend_y = height - 44
    body = "\n".join([
        f'<ellipse cx="{a[0]}" cy="{a[1]}" rx="{n(ra * 2.4)}" ry="{n(ra * 2.1)}" fill="url(#glowA)"/>',
        f'<ellipse cx="{b[0]}" cy="{b[1]}" rx="{n(rb * 2.8)}" ry="{n(rb * 2.6)}" fill="url(#glowB)"/>',
        f'<path d="{link}{back}" fill="none" stroke="#fff" stroke-opacity=".13" stroke-width="1.5" stroke-dasharray="3 7"/>',
        galaxy(*a, personal["total"], personal["active"], spacing, SOFT, dot=dot),
        galaxy(*b, org["total"], org["active"], spacing, LILAC, dot=dot, reverse=True, delay=.5),
        packets(link, 2, 5, "#fff"), packets(back, 2, 5, "#fff"),
        text(a[0], a[1] + ra + label * 1.7, f"{personal['total']} pessoais", label, fill="#c4ceff", weight=600, anchor="middle"),
        text(b[0], b[1] + rb + label * 1.7, f"{org['total']} na HyppeSocial", label, fill="#dccbff", weight=600, anchor="middle"),
        f'<g class="rise">{text(left - 4, name_y, "Matheus Villar", name_size, weight=800, extra="letter-spacing=" + chr(34) + "-2.5" + chr(34))}</g>',
        '<g class="rise" style="animation-delay:.15s">' + "".join(
            text(left, role_y + i * role_size * 1.4, role, role_size, fill="#c9cfe0") for i, role in enumerate(roles)) + "</g>",
        text(left, type_y, "›", type_size, fill=GREEN, weight=700, family=MONO), typed,
        f'<circle cx="{left + 8}" cy="{legend_y - label * .34:.1f}" r="6" fill="{GREEN}"/>',
        text(left + 26, legend_y, f"Cada ponto é um repositório. Verde: ativo nos últimos {metrics['activeDays']} dias.", label - 3 if not mobile else 23, fill=MUTED),
    ])
    return document(width, height, "Matheus Villar, desenvolvedor full-stack e fundador da HyppeSocial",
                    f"Duas galáxias em que cada ponto é um repositório: {personal['total']} pessoais e {org['total']} da HyppeSocial. "
                    f"Dos {total}, {active} receberam push nos últimos {metrics['activeDays']} dias.", body, css=css, defs=defs)


ICONS = {
    "growth": '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "card": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3 10h18"/><path d="M7 15h4"/>',
    "people": '<circle cx="9" cy="8" r="3.5"/><path d="M3 20c0-3.5 2.7-5.5 6-5.5s6 2 6 5.5"/><path d="M16 5a3.5 3.5 0 0 1 0 6.5"/><path d="M18 15c2 .7 3 2.500 3 5"/>',
    "pulse": '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
    "check": '<path d="M12 3 4.5 6v5.500c0 4.600 3.200 8.400 7.500 9.500 4.300-1.100 7.500-4.900 7.500-9.500V6z"/><path d="m9 12 2 2 4-4"/>',
    "projects": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
    "stack": '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 12.5 9 5 9-5"/><path d="m3 17 9 5 9-5"/>',
    "numbers": '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>',
    "marketing": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2" fill="#fff"/>',
}
SECTIONS = [
    ("hyppesocial", "HyppeSocial", "No que venho trabalhando ultimamente", "No que venho trabalhando", "growth"),
    ("projetos", "Projetos", "O que está aberto para você usar e ler", "Abertos para você usar e ler", "projects"),
    ("stack", "Da API ao deploy", "As ferramentas que uso em cada etapa", "O que uso em cada etapa", "stack"),
    ("numeros", "Em números", "Repositórios públicos e privados, meus e da HyppeSocial", "Públicos, privados e HyppeSocial", "numbers"),
    ("alem-do-codigo", "Além do código", "O que aprendi com marketing de performance", "Marketing de performance", "marketing"),
]


def section(title: str, subtitle: str, icon: str, mobile: bool) -> str:
    width, height = (720, 168) if mobile else (1280, 150)
    size, label, gx, fade = (50, 30, 690, .35) if mobile else (42, 22, 1150, .75)
    middle, left = height / 2, 32 if mobile else 40
    tile = 96 if mobile else 78
    x, scale = left + tile + 28, tile / 36
    body = "\n".join([
        f'<ellipse cx="90" cy="{n(middle)}" rx="480" ry="190" fill="url(#glowA)"/>',
        f'<g opacity="{fade}">{galaxy(gx, middle, 90, 0, 14, SOFT, dot=2.6)}</g>',
        f'<rect width="6" height="{height}" fill="url(#tile)"/>',
        f'<rect x="{left}" y="{n(middle - tile / 2)}" width="{tile}" height="{tile}" rx="{n(tile * .26)}" fill="url(#tile)"/>',
        f'<g transform="translate({n(left + tile / 2 - 12 * scale)} {n(middle - 12 * scale)}) scale({scale:.2f})" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>',
        text(x, middle + size * .05, title, size, weight=800, extra='letter-spacing="-0.8"'),
        text(x + 1, middle + size * .05 + label * 1.5, subtitle, label, fill=MUTED),
    ])
    return document(width, height, title, subtitle, body)


STAGES = [
    ("Interface", ["React e Next.js", "Tailwind CSS", "SwiftUI (explorando)"], SOFT),
    ("API", ["Node.js e TypeScript", "Python e Flask", "PHP"], LILAC),
    ("Dados", ["PostgreSQL e MySQL", "SQLite e Supabase", "Drizzle ORM e Zod"], "#ffd166"),
    ("Deploy", ["Linux", "Vercel", "GitHub Actions"], GREEN),
]
AUTOMATION = "Python, Selenium, OpenAI API e Bash"


def stack(mobile: bool) -> str:
    parts = ['<ellipse cx="50%" cy="50%" rx="55%" ry="70%" fill="url(#glowA)" opacity=".6"/>']
    if mobile:
        width, height, card_w, card_h, size = 720, 1082, 560, 196, 27
        boxes = [(40, 36 + i * 220) for i in range(4)]
        auto = (40, 36 + 4 * 220, 640, 130)
        flow = f"M320 60L320 {boxes[3][1] + 60}"
        back = f"M640 {auto[1]}V134H600"
    else:
        width, height, card_w, card_h, size = 1280, 420, 270, 216, 22
        boxes = [(40 + i * 310, 40) for i in range(4)]
        auto = (270, 308, 740, 76)
        flow = "M175 148H1105"
        back = "M1105 256V346H175V256"
    parts += [f'<path d="{flow}" stroke="#fff" stroke-opacity=".3" stroke-width="2" stroke-dasharray="4 7" fill="none"/>',
              f'<path d="{back}" stroke="{GREEN}" stroke-opacity=".45" stroke-width="2" stroke-dasharray="4 7" fill="none"/>',
              packets(flow, 4, 6, "#fff", 6), packets(back, 3, 6, GREEN, 6)]
    for i, ((x, y), (name, tools, color)) in enumerate(zip(boxes, STAGES)):
        parts.append(f'<g class="rise" style="animation-delay:{i * .12:.2f}s"><rect x="{x}" y="{y}" width="{card_w}" height="{card_h}" rx="18" fill="#171c2b" stroke="{color}" stroke-opacity=".45"/>'
                     f'<circle cx="{x + 32}" cy="{y + size * 1.55:.1f}" r="7" fill="{color}"/>'
                     + text(x + 52, y + size * 1.9, name, n(size * 1.3), weight=750)
                     + "".join(text(x + 26, y + size * ((3.6 if mobile else 4.1) + k * (1.4 if mobile else 1.75)), tool, size, fill="#c9cfe0") for k, tool in enumerate(tools)) + "</g>")
    x, y, w, h = auto
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="#12231f" stroke="{GREEN}" stroke-opacity=".5"/>')
    if mobile:
        parts += [text(x + 26, y + 52, "Automação", 35, weight=750), text(x + 26, y + 96, AUTOMATION, 27, fill="#c9cfe0")]
    else:
        parts += [text(x + 28, y + 47, "Automação", 28, weight=750), text(x + w - 28, y + 46, AUTOMATION, 22, fill="#c9cfe0", anchor="end")]
    desc = "; ".join(f"{name}: {', '.join(tools)}" for name, tools, _ in STAGES) + f"; Automação: {AUTOMATION}."
    return document(width, height, "Da interface ao deploy, com automação fechando o ciclo", desc, "\n".join(parts))


def odometer(x, y, value: str, size: int, color: str, index: int) -> str:
    """Dígitos que rolam até o valor final. Sem animação, mostra o valor direto."""
    out, cursor, line = [], x, size * 1.2
    for k, char in enumerate(value):
        if not char.isdigit():
            out.append(text(cursor, y, char, size, fill=color, weight=800))
            cursor += size * .3
            continue
        digit = int(char)
        column = "".join(text(cursor + size * .31, y + (d - digit) * line, str(d), size, fill=color, weight=800, anchor="middle") for d in range(digit + 1))
        out.append(f'<g class="roll" style="--from:{digit * line:.1f}px;animation-delay:{index * .12 + k * .1:.2f}s">{column}</g>')
        cursor += size * .62
    return f'<g clip-path="url(#digits{index})">{"".join(out)}</g>'


def numbers(metrics: dict, mobile: bool) -> str:
    personal, org = metrics["personal"], metrics["org"]
    items = [
        (thousands(personal["total"] + org["total"]), "repositórios", f"{personal['total']} pessoais + {org['total']} HyppeSocial", TEXT),
        (thousands(personal["active"] + org["active"]), "em desenvolvimento ativo", f"{personal['active']} pessoais + {org['active']} HyppeSocial", GREEN),
        (thousands(metrics["contributions"]["lastYear"]), "contribuições", "nos últimos 12 meses", TEXT),
    ]
    if mobile:
        width, height, size, bar_y, left = 720, 990, 100, 752, 48
        spots = [(48, 124 + i * 212) for i in range(3)]
        label, small, columns = 31, 25, 2
    else:
        width, height, size, bar_y, left = 1280, 400, 92, 284, 56
        spots = [(56 + i * 410, 122) for i in range(3)]
        label, small, columns = 25, 20, 6
    defs, parts = "", ['<ellipse cx="20%" cy="10%" rx="55%" ry="75%" fill="url(#glowA)" opacity=".7"/>',
                       '<ellipse cx="95%" cy="100%" rx="45%" ry="70%" fill="url(#glowB)" opacity=".7"/>']
    for i, ((x, y), (value, name, detail, color)) in enumerate(zip(spots, items)):
        defs += f'\n    <clipPath id="digits{i}"><rect x="{x - 4}" y="{n(y - size * .92)}" width="390" height="{n(size * 1.06)}"/></clipPath>'
        parts += [odometer(x, y, value, size, color, i), text(x + 2, y + label * 1.7, name, label, weight=650),
                  text(x + 2, y + label * 1.7 + small * 1.55, detail, small, fill=MUTED)]

    totals: dict[str, int] = {}
    for source in (personal, org):
        for name, count in source["languages"].items():
            totals[name] = totals.get(name, 0) + count
    ranked = sorted(totals.items(), key=lambda item: -item[1])
    top = [item for item in ranked if item[0] in LANGUAGE_COLORS]
    others = sum(count for name, count in ranked if name not in LANGUAGE_COLORS)
    top += [("Outras", others)] if others else []
    whole, bar_w, cursor = sum(count for _, count in top), width - 2 * left, float(left)
    defs += f'\n    <clipPath id="bar"><rect class="grow" x="{left}" y="{bar_y}" width="{bar_w}" height="18" rx="9"/></clipPath>'
    parts.append(text(left, bar_y - 20, "Linguagem principal, por número de repositórios", small, fill=MUTED))
    segments = ""
    for i, (name, count) in enumerate(top):
        w = bar_w * count / whole
        segments += f'<rect x="{n(cursor)}" y="{bar_y}" width="{n(w - 2)}" height="18" fill="{LANGUAGE_COLORS[name]}"/>'
        cursor += w
        lx, ly = left + (i % columns) * (bar_w / columns), bar_y + 60 + (i // columns) * 44
        parts += [f'<circle cx="{n(lx + 7)}" cy="{n(ly - small * .34)}" r="7" fill="{LANGUAGE_COLORS[name]}"/>',
                  text(lx + 22, ly, f"{name} {count}", small, fill="#dfe3ee")]
    parts.append(f'<g clip-path="url(#bar)">{segments}</g>')
    dates = [metrics[key]["updatedAt"] for key in ("personal", "org", "contributions")]
    year, month, day = min(dates).split("-")
    parts.append(text(width - left, height - 22, f"Atualizado em {day}/{month}/{year}", small - 3, fill="#8b93aa", anchor="end"))
    css = ROLL_CSS + """
    @keyframes grow { from { transform: scaleX(0) } }
    .grow { transform-box: fill-box; transform-origin: left; animation: grow 1.4s cubic-bezier(.2,.8,.2,1) .3s backwards }"""
    desc = "; ".join(f"{value} {name} ({detail})" for value, name, detail, _ in items)
    return document(width, height, "Atividade no GitHub em números", desc, "\n".join(parts), css=css, defs=defs)


WORK = [
    ("card", "Pagamentos", ["Checkout em etapas,", "com Pix e cartão"]),
    ("people", "CRM", ["Pedidos, clientes e campanhas", "de e-mail em um só painel"]),
    ("pulse", "API de métricas", ["Dados de redes sociais com", "cache e monitoramento"]),
    ("check", "Qualidade", ["Testes e acompanhamento dos", "serviços 24 horas por dia"]),
]


def work(mobile: bool) -> str:
    if mobile:
        width, height, card_w, card_h, size = 720, 796, 640, 166, 27
        spots = [(40, 40 + i * 184) for i in range(4)]
    else:
        width, height, card_w, card_h, size = 1280, 372, 590, 136, 22
        spots = [(40 + (i % 2) * 610, 40 + (i // 2) * 156) for i in range(4)]
    parts = ['<ellipse cx="15%" cy="0%" rx="60%" ry="90%" fill="url(#glowB)" opacity=".8"/>',
             '<ellipse cx="90%" cy="100%" rx="50%" ry="90%" fill="url(#glowA)" opacity=".8"/>']
    tile = card_h - 68
    for i, ((x, y), (icon, name, lines)) in enumerate(zip(spots, WORK)):
        scale, left = tile / 38, x + 28 + tile + 26
        parts.append(
            f'<g class="rise" style="animation-delay:{i * .12:.2f}s"><rect x="{x}" y="{y}" width="{card_w}" height="{card_h}" rx="18" fill="#171c2b" stroke="{LILAC}" stroke-opacity=".35"/>'
            f'<rect x="{x + 28}" y="{y + 34}" width="{tile}" height="{tile}" rx="{n(tile * .26)}" fill="url(#tile)"/>'
            f'<g transform="translate({n(x + 28 + tile / 2 - 12 * scale)} {n(y + 34 + tile / 2 - 12 * scale)}) scale({scale:.2f})" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>'
            + text(left, y + card_h / 2 - size * .95, name, n(size * 1.25), weight=750)
            + "".join(text(left, y + card_h / 2 + size * (.55 + k * 1.35), line, size, fill="#c9cfe0") for k, line in enumerate(lines)) + "</g>")
    desc = "; ".join(f"{name}: {' '.join(lines)}" for _, name, lines in WORK)
    return document(width, height, "No que venho trabalhando na HyppeSocial", desc, "\n".join(parts))


# valor que rola, complemento, nome, detalhe em até três linhas
MARKETING = [
    ("43", "%", "taxa de conversão", ["cliques no Google Ads que", "viraram conversão, na média", "de 2025 no mercado de SMM"]),
    ("20", "mil+", "clientes em 2025", ["no ecossistema de lojas", "da HyppeSocial"]),
    ("100", "mil+", "conversões", ["no mercado de SMM"]),
    ("2", "anos+", "de mídia paga", ["com Google Ads", "e Meta Ads"]),
]


def marketing(mobile: bool) -> str:
    if mobile:
        width, height, size, label, small = 720, 590, 92, 30, 24
        spots = [(44 + (i % 2) * 340, 122 + (i // 2) * 284) for i in range(4)]
    else:
        width, height, size, label, small = 1280, 276, 84, 25, 20
        spots = [(56 + i * 306, 116) for i in range(4)]
    defs, parts = "", ['<ellipse cx="10%" cy="100%" rx="50%" ry="90%" fill="url(#glowB)" opacity=".7"/>',
                       '<ellipse cx="90%" cy="0%" rx="50%" ry="90%" fill="url(#glowA)" opacity=".7"/>']
    for i, ((x, y), (value, unit, name, details)) in enumerate(zip(spots, MARKETING)):
        defs += f'\n    <clipPath id="digits{i}"><rect x="{x - 4}" y="{n(y - size * .92)}" width="300" height="{n(size * 1.06)}"/></clipPath>'
        parts += [odometer(x, y, value, size, TEXT, i),
                  text(x + len(value) * size * .62 + 8, y, unit, n(size * .48), fill=LILAC, weight=750),
                  text(x + 2, y + label * 1.7, name, label, weight=650)]
        parts += [text(x + 2, y + label * 1.7 + small * (1.55 + k * 1.35), line, small, fill=MUTED) for k, line in enumerate(details)]
    desc = "; ".join(f"{value} {unit} {name} {' '.join(details)}" for value, unit, name, details in MARKETING)
    return document(width, height, "Marketing de performance em números", desc, "\n".join(parts), css=ROLL_CSS, defs=defs)


def principle(mobile: bool) -> str:
    if mobile:
        width, height, size, small, left = 720, 420, 46, 27, 48
        lines, notes = ["Entendo como as pessoas", "usam o que eu faço", "e transformo isso em", "produto melhor."], [
            "Foi o que o marketing me ensinou, e vale", "para código, produto e operação."]
        accent = 2
    else:
        width, height, size, small, left = 1280, 226, 42, 23, 60
        lines, notes = ["Entendo como as pessoas usam o que eu faço", "e transformo isso em produto melhor."], [
            "Foi o que o marketing me ensinou, e vale para código, produto e operação."]
        accent = 1
    defs = f"""
    <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="{left}" y1="0" x2="{left + width * .6:.0f}" y2="0"><stop offset="0" stop-color="{SOFT}"/><stop offset="1" stop-color="{LILAC}"/></linearGradient>"""
    parts = ['<ellipse cx="0%" cy="50%" rx="55%" ry="110%" fill="url(#glowB)"/>',
             '<ellipse cx="100%" cy="50%" rx="45%" ry="110%" fill="url(#glowA)" opacity=".7"/>',
             f'<rect width="8" height="{height}" fill="url(#tile)"/>']
    top = size * 1.75
    for i, line in enumerate(lines):
        parts.append(f'<g class="rise" style="animation-delay:{i * .15:.2f}s">'
                     + text(left, top + i * size * 1.28, line, size, fill="url(#shine)" if i >= accent else TEXT, weight=800, extra='letter-spacing="-0.8"') + "</g>")
    base = top + (len(lines) - 1) * size * 1.28 + small * 2.1
    parts += [text(left + 1, base + i * small * 1.4, note, small, fill="#b9c0d4") for i, note in enumerate(notes)]
    return document(width, height, " ".join(lines), " ".join(notes), "\n".join(parts), defs=defs)


def main() -> None:
    metrics = json.loads((ROOT / "data" / "metrics.json").read_text(encoding="utf-8"))
    ASSETS.mkdir(exist_ok=True)
    files = {}
    for suffix, mobile in (("", False), ("-mobile", True)):
        files[f"hero{suffix}"] = hero(metrics, mobile)
        files[f"stack{suffix}"] = stack(mobile)
        files[f"numeros{suffix}"] = numbers(metrics, mobile)
        files[f"marketing{suffix}"] = marketing(mobile)
        files[f"principio{suffix}"] = principle(mobile)
        files[f"hyppesocial{suffix}"] = work(mobile)
        for slug, title, subtitle, short, icon in SECTIONS:
            files[f"secao-{slug}{suffix}"] = section(title, short if mobile else subtitle, icon, mobile)
    for name, svg in files.items():
        (ASSETS / f"{name}.svg").write_text(svg, encoding="utf-8")
    print(f"{len(files)} SVGs em {ASSETS.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
