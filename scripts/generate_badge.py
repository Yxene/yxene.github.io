import os
import time
import requests
from collections import Counter

API_KEY = os.environ.get("ROOT_ME_API_KEY")
AUTHOR_ID = os.environ.get("ROOT_ME_AUTHOR_ID")
BASE_URL = "https://api.www.root-me.org"
COOKIES = {"api_key": API_KEY}

CATEGORIES = {
    "68": "Web - Serveur",
    "16": "Web - Client",
    "18": "Cryptanalyse",
    "182": "Réseau",
    "70": "Forensic",
    "203": "App - Système",
    "189": "App - Script",
    "69": "Cracking",
    "17": "Programmation",
    "67": "Stéganographie",
    "208": "Réaliste",
}

THEMES = {
    "light": {
        "bg": "#ffffff",
        "border": "#e0e4e8",
        "card_bg": "#f5f7f9",
        "title": "#00796b",       # Teal foncé pour contraste sur blanc
        "accent": "#3f51b5",      # Indigo (accent light)
        "text_main": "#1c2127",
        "text_muted": "#5a6577",
        "bar_bg": "#e2e8f0",
        "bar_fill": "#009688",    # Teal (primary light)
    },
    "dark": {
        "bg": "#1e2129",          # Surface slate Material for MkDocs
        "border": "#323746",
        "card_bg": "#272b36",
        "title": "#ffb300",       # Amber (primary dark)
        "accent": "#ffc107",      # Amber (accent dark)
        "text_main": "#eceff4",
        "text_muted": "#9aa5b8",
        "bar_bg": "#343948",
        "bar_fill": "#ffb300",    # Amber (primary dark)
    },
}

FONT_STACK = "Roboto, -apple-system, BlinkMacSystemFont, sans-serif"


def fetch_profile():
    resp = requests.get(f"{BASE_URL}/auteurs/{AUTHOR_ID}", cookies=COOKIES, timeout=15)
    resp.raise_for_status()
    return resp.json()


def fetch_all_challenges():
    """Récupère l'ensemble des challenges pour connaître le total par catégorie."""
    total_per_cat = Counter()
    debut = 0
    while True:
        resp = requests.get(
            f"{BASE_URL}/challenges",
            params={"debut_challenges": debut},
            cookies=COOKIES,
            timeout=15,
        )
        if resp.status_code != 200:
            break
        data = resp.json()
        items = data[0] if isinstance(data, list) and len(data) > 0 else data
        if not isinstance(items, dict) or not items:
            break

        for ch in items.values():
            rubrique = str(ch.get("id_rubrique", ""))
            if rubrique in CATEGORIES:
                total_per_cat[rubrique] += 1

        if len(items) < 50:
            break
        debut += 50
        time.sleep(0.6)

    return total_per_cat


def render_svg(profile, total_per_cat, theme_name):
    palette = THEMES[theme_name]
    nom = profile.get("nom", "Joueur")
    score = profile.get("score", 0)
    position = profile.get("position", "N/A")
    rang = str(profile.get("rang", "")).capitalize()
    validations = profile.get("validations", [])
    total_solved = len(validations)

    solved_per_cat = Counter(str(v.get("id_rubrique", "")) for v in validations)

    width = 460
    bar_max_width = 175
    rows_svg = ""
    y_offset = 124
    row_step = 28

    for cat_id, cat_name in CATEGORIES.items():
        solved = solved_per_cat.get(cat_id, 0)
        total = total_per_cat.get(cat_id, 0)
        pct = round((solved / total) * 100) if total > 0 else 0
        bar_width = round((pct / 100) * bar_max_width)

        rows_svg += f"""
        <g transform="translate(20, {y_offset})">
            <text x="0" y="13" fill="{palette['text_main']}" font-size="13.5" font-family="{FONT_STACK}">{cat_name}</text>
            <rect x="142" y="3" width="{bar_max_width}" height="11" rx="5.5" fill="{palette['bar_bg']}"/>
            <rect x="142" y="3" width="{bar_width}" height="11" rx="5.5" fill="{palette['bar_fill']}"/>
            <text x="328" y="13" fill="{palette['text_muted']}" font-size="12.5" font-family="{FONT_STACK}">{pct}% ({solved}/{total})</text>
        </g>
        """
        y_offset += row_step

    total_height = y_offset + 14

    return f"""<svg width="{width}" height="{total_height}" viewBox="0 0 {width} {total_height}" xmlns="http://www.w3.org/2000/svg">
    <rect width="{width}" height="{total_height}" rx="10" fill="{palette['bg']}" stroke="{palette['border']}" stroke-width="1.5"/>

    <!-- En-tête -->
    <text x="20" y="34" fill="{palette['title']}" font-size="20" font-weight="bold" font-family="{FONT_STACK}">Root-Me - {nom}</text>

    <!-- Statistiques globales -->
    <g transform="translate(20, 52)">
        <rect width="130" height="50" rx="6" fill="{palette['card_bg']}" stroke="{palette['border']}" stroke-width="1"/>
        <text x="65" y="19" text-anchor="middle" fill="{palette['text_muted']}" font-size="11" font-family="{FONT_STACK}">CLASSEMENT</text>
        <text x="65" y="40" text-anchor="middle" fill="{palette['text_main']}" font-size="17" font-weight="bold" font-family="{FONT_STACK}">#{position}</text>

        <rect x="145" width="130" height="50" rx="6" fill="{palette['card_bg']}" stroke="{palette['border']}" stroke-width="1"/>
        <text x="210" y="19" text-anchor="middle" fill="{palette['text_muted']}" font-size="11" font-family="{FONT_STACK}">POINTS</text>
        <text x="210" y="40" text-anchor="middle" fill="{palette['text_main']}" font-size="17" font-weight="bold" font-family="{FONT_STACK}">{score}</text>

        <rect x="290" width="130" height="50" rx="6" fill="{palette['card_bg']}" stroke="{palette['border']}" stroke-width="1"/>
        <text x="355" y="19" text-anchor="middle" fill="{palette['text_muted']}" font-size="11" font-family="{FONT_STACK}">CHALLENGES</text>
        <text x="355" y="40" text-anchor="middle" fill="{palette['text_main']}" font-size="17" font-weight="bold" font-family="{FONT_STACK}">{total_solved}</text>
    </g>

    <!-- Détail par catégorie -->
    {rows_svg}
</svg>"""


def main():
    if not API_KEY:
        raise ValueError("La variable d'environnement ROOT_ME_API_KEY est manquante.")

    profile_data = fetch_profile()
    totals = fetch_all_challenges()

    os.makedirs("docs/assets", exist_ok=True)
    for theme_name in ("light", "dark"):
        svg_content = render_svg(profile_data, totals, theme_name)
        output_path = f"docs/assets/rootme-badge-{theme_name}.svg"
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(svg_content)
        print(f"Généré : {output_path}")


if __name__ == "__main__":
    main()