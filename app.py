# ==============================================================================
# app.py — Dashboard Club Pro (EA Sports FC 26 & FC 27) en Python Dash
# Équivalent complet de global.R + ui.R + server.R (7 onglets + Mode Jour/Nuit)
# ==============================================================================

import os
import re
import urllib.parse
import unicodedata
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dash import Dash, html, dcc, Input, Output, State, ctx, no_update
import dash_bootstrap_components as dbc

# ==============================================================================
# 1. CONFIGURATION DU CLUB & PALETTE IDENTITAIRE
# ==============================================================================

CLUB_NAME     = "Farmers Corp"
CLUB_SUBTITLE = "EA SPORTS FC 26 & FC 27 • ANALYSE & STATISTIQUES DU CLUB"
DATA_FILE     = "ClubPro_data.csv"

PLAYER_COLORS = {
    "Benjamin": "#38BDF8",
    "Erwan":    "#10B981",
    "Merlin":   "#A78BFA",
    "Antonin":  "#F59E0B",
    "Stéphane": "#F472B6",
    "Nicolas":  "#FB7185",
    "Marian":   "#2DD4BF",
}

ROLE_COLORS = {
    "Buteur":    "#10B981",
    "Milieu":    "#38BDF8",
    "Gardien":   "#F59E0B",
    "Défenseur": "#A78BFA",
}

MOIS_FR = [
    "", "Jan", "Fév", "Mars", "Avr", "Mai", "Juin",
    "Juil", "Août", "Sept", "Oct", "Nov", "Déc"
]

GRAPH_CONFIG = {"displayModeBar": False}


def make_graph(graph_id: str, height: int = 300):
    return html.Div(
        dcc.Graph(
            id=graph_id,
            config=GRAPH_CONFIG,
            responsive=True,
            style={"height": "100%", "width": "100%"},
        ),
        className="fc-graph-box",
        style={"height": f"{height}px"},
    )


def get_player_color(player_name: str) -> str:
    if not player_name or pd.isna(player_name):
        return "#64748B"
    if player_name in PLAYER_COLORS:
        return PLAYER_COLORS[player_name]
    fallback = ["#60A5FA", "#34D399", "#FBBF24", "#C084FC", "#F87171", "#22D3EE"]
    return fallback[sum(ord(c) for c in str(player_name)) % len(fallback)]


def hex_to_rgba(hex_col: str, alpha: float = 0.2) -> str:
    h = hex_col.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


# ==============================================================================
# 2. GESTION NATIVE DES VISUELS (assets/logo/ & assets/photos/)
# ==============================================================================

def strip_accents(s) -> str:
    if pd.isna(s):
        return ""
    return "".join(
        c for c in unicodedata.normalize("NFKD", str(s))
        if not unicodedata.combining(c)
    )


def find_club_logo():
    for fname in ["club_logo.svg", "club_logo.png", "club_logo.webp", "club_logo.jpg"]:
        if os.path.exists(os.path.join("assets", "logo", fname)):
            return f"/assets/logo/{fname}"
    return None


CLUB_LOGO_PATH = find_club_logo()

FALLBACK_LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" fill="none">'
    '<defs><linearGradient id="g" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#38BDF8"/><stop offset="100%" stop-color="#10B981"/>'
    '</linearGradient></defs>'
    '<path d="M24 3L41 9.5V23.5C41 34.2 33.7 42.1 24 45.5C14.3 42.1 7 34.2 7 23.5V9.5L24 3Z" '
    'fill="#121826" stroke="url(#g)" stroke-width="2.5"/>'
    '<path d="M24 8.5L36 13V23C36 30.8 30.9 36.7 24 39.5C17.1 36.7 12 30.8 12 23V13L24 8.5Z" '
    'fill="rgba(56,189,248,0.08)"/>'
    '<text x="24" y="28" text-anchor="middle" fill="#F8FAFC" '
    'font-family="Space Grotesk, sans-serif" font-weight="700" font-size="13" letter-spacing="1">FC</text>'
    '</svg>'
)
FALLBACK_LOGO_URI = "data:image/svg+xml;utf8," + urllib.parse.quote(FALLBACK_LOGO_SVG)


def render_club_logo(size=38, class_name="club-logo-img"):
    src = CLUB_LOGO_PATH if CLUB_LOGO_PATH else FALLBACK_LOGO_URI
    return html.Img(
        src=src,
        alt=CLUB_NAME,
        className=class_name,
        style={"width": f"{size}px", "height": f"{size}px", "objectFit": "contain"},
    )


def find_player_photo(player_name: str):
    if not player_name or pd.isna(player_name):
        return None
    variants = list(dict.fromkeys([
        player_name,
        player_name.lower(),
        strip_accents(player_name),
        strip_accents(player_name).lower(),
    ]))
    for b in variants:
        for ext in ["png", "jpg", "jpeg", "webp"]:
            if os.path.exists(os.path.join("assets", "photos", f"{b}.{ext}")):
                return f"/assets/photos/{b}.{ext}"
    return None


def get_initials(name: str) -> str:
    if not name or pd.isna(name):
        return "?"
    parts = str(name).strip().split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return parts[0][:2].upper()


def render_player_avatar(player_name: str, size=40, border_color=None):
    col = border_color or get_player_color(player_name)
    photo = find_player_photo(player_name)
    if photo:
        return html.Div(
            html.Img(src=photo, alt=player_name, className="player-avatar-img"),
            className="player-avatar-wrap",
            style={
                "width": f"{size}px",
                "height": f"{size}px",
                "borderColor": col,
                "boxShadow": f"0 0 12px {col}33",
            },
        )
    font_sz = max(11, round(size * 0.36))
    return html.Div(
        get_initials(player_name),
        className="player-avatar-fallback",
        style={
            "width": f"{size}px",
            "height": f"{size}px",
            "fontSize": f"{font_sz}px",
            "borderColor": col,
            "background": f"linear-gradient(135deg, {col}33 0%, {col}88 100%)",
            "boxShadow": f"0 0 12px {col}22",
        },
    )


# ==============================================================================
# 3. UTILITAIRES MATHÉMATIQUES & COMPOSANTS UI RÉUTILISABLES
# ==============================================================================

def safe_div(num, den, mult=1.0, default=0.0):
    if pd.isna(den) or den == 0 or pd.isna(num):
        return default
    res = (num / den) * mult
    return default if np.isinf(res) or pd.isna(res) else float(res)


def fmt_fr_date(dt, with_time=False) -> str:
    if pd.isna(dt):
        return "—"
    d, m, y = dt.day, MOIS_FR[dt.month], dt.year
    if with_time:
        return f"{d:02d} {m} {y} • {dt.hour:02d}:{dt.minute:02d}"
    return f"{d:02d} {m} {y}"


def rating_color(val) -> str:
    if pd.isna(val):
        return "#64748B"
    if val >= 8.5:
        return "#38BDF8"
    if val >= 7.5:
        return "#10B981"
    if val >= 6.5:
        return "#F59E0B"
    return "#EF4444"


def render_rating_pill(val):
    if pd.isna(val):
        return html.Span("—", className="rating-pill rating-na")
    col = rating_color(val)
    return html.Span(
        f"{val:.2f}",
        className="rating-pill",
        style={
            "background": f"{col}22",
            "color": col,
            "border": f"1px solid {col}55",
        },
    )


def render_result_badge(res: str, ragequit: bool = False):
    code = {"Victoire": "V", "Nul": "N", "Défaite": "D"}.get(res, "?")
    cls = {
        "Victoire": "res-badge res-win",
        "Nul": "res-badge res-draw",
        "Défaite": "res-badge res-loss",
    }.get(res, "res-badge")
    items = [html.Span(code, className=cls)]
    if ragequit:
        items.append(html.Span("RQ", className="rq-tag", title="Rage-Quit adverse provoqué"))
    return html.Div(items, className="d-inline-flex align-items-center justify-content-center")


def render_bar_cell(value, max_val=100, color="#38BDF8", suffix="%", digits=1):
    if pd.isna(value):
        return html.Span("—", className="text-muted")
    pct = min(100.0, max(0.0, safe_div(value, max_val, 100.0, 0.0)))
    return html.Div(
        [
            html.Div(f"{value:.{digits}f}{suffix}", className="bar-cell-label"),
            html.Div(
                html.Div(className="bar-cell-fill", style={"width": f"{pct:.1f}%", "background": color}),
                className="bar-cell-track",
            ),
        ],
        className="bar-cell",
    )


def render_empty_state(
    title="Aucune donnée disponible",
    subtitle="Ajuste ou réinitialise les filtres globaux pour afficher les statistiques.",
):
    return html.Div(
        [
            html.I(className="bi bi-funnel empty-state-icon", style={"fontSize": "2.2rem"}),
            html.H5(title, className="empty-state-title mt-2"),
            html.P(subtitle, className="empty-state-sub"),
        ],
        className="empty-state-card",
    )


def empty_figure(message="Aucune donnée disponible", light=False) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        x=0.5, y=0.5, xref="paper", yref="paper",
        showarrow=False,
        font=dict(size=13, color="#64748B" if light else "#94A3B8", family="Inter, sans-serif"),
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(l=20, r=20, t=20, b=20),
    )
    return fig


def style_plotly(fig: go.Figure, light: bool = False, height: int = 300) -> go.Figure:
    txt_col    = "#475569" if light else "#94A3B8"
    legend_col = "#1E293B" if light else "#CBD5E1"
    grid_col   = "rgba(15,23,42,0.08)" if light else "rgba(255,255,255,0.06)"
    axis_col   = "rgba(15,23,42,0.18)" if light else "rgba(255,255,255,0.12)"
    tt_bg      = "rgba(255,255,255,0.97)" if light else "rgba(15,23,42,0.96)"
    tt_border  = "rgba(15,23,42,0.14)" if light else "rgba(255,255,255,0.14)"
    tt_txt     = "#0F172A" if light else "#F8FAFC"

    fig.update_layout(
        autosize=True,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=12, color=txt_col),
        hoverlabel=dict(bgcolor=tt_bg, bordercolor=tt_border, font=dict(color=tt_txt, size=12, family="Inter, sans-serif")),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5,
            font=dict(color=legend_col, size=12), bgcolor="rgba(0,0,0,0)",
        ),
    )
    fig.update_xaxes(showgrid=False, linecolor=axis_col, tickfont=dict(color=txt_col))
    fig.update_yaxes(gridcolor=grid_col, zeroline=False, tickfont=dict(color=txt_col))
    return fig


# ==============================================================================
# 4. CHARGEMENT & NETTOYAGE STRICT DE ClubPro_data.csv
# ==============================================================================

def normalize_header(h: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", strip_accents(h).lower()).strip("_")


def resolve_col(df: pd.DataFrame, aliases: list, default=np.nan) -> pd.Series:
    norm_map = {normalize_header(c): c for c in df.columns}
    for a in aliases:
        key = normalize_header(a)
        if key in norm_map:
            return df[norm_map[key]]
    return pd.Series([default] * len(df), index=df.index)


def parse_fr_num(series: pd.Series) -> pd.Series:
    s = (
        series.astype(str)
        .str.strip()
        .str.replace("%", "", regex=False)
        .str.replace(r"\s+", "", regex=True)
        .str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(s, errors="coerce")


def rename_player_pseudo(series: pd.Series) -> pd.Series:
    mapping = {
        "benpron": "Benjamin", "benjamin": "Benjamin",
        "erwanbrghr": "Erwan", "erwanbgh": "Erwan", "erwan": "Erwan",
        "lumineryt": "Merlin", "luminer": "Merlin", "merlin": "Merlin",
        "pindepeace": "Antonin", "pindepisse": "Antonin", "antonin": "Antonin",
        "foxrayy": "Stéphane", "foxray": "Stéphane", "stephane": "Stéphane", "stéphane": "Stéphane",
        "nicozebi": "Nicolas", "nicozeubi": "Nicolas", "nicolas": "Nicolas",
        "naikadd": "Marian", "marian": "Marian",
    }
    cleaned = series.astype(str).str.strip()
    return cleaned.str.lower().map(mapping).fillna(cleaned)


def load_fc_data(path: str = DATA_FILE) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Fichier introuvable : {path}. Place {DATA_FILE} à côté de app.py.")

    with open(path, "rb") as f:
        sample = f.read(65536)
    try:
        sample.decode("utf-8")
        enc = "utf-8-sig"
    except UnicodeDecodeError:
        enc = "cp1252"

    with open(path, "r", encoding=enc, errors="replace") as f:
        first_line = f.readline()
    sep = ";" if first_line.count(";") >= first_line.count(",") else ","

    raw = pd.read_csv(path, sep=sep, dtype=str, encoding=enc)
    raw.columns = [c.lstrip("\ufeff").strip() for c in raw.columns]

    id_match_raw  = resolve_col(raw, ["ID Match", "ID_Match", "Match_ID", "MatchID", "ID"])
    date_raw      = resolve_col(raw, ["Date", "Date Match", "Timestamp"])
    opus_raw      = resolve_col(raw, ["Opus", "Jeu", "Version", "FC", "Edition"], default="FC26")
    type_raw      = resolve_col(raw, ["Type", "Compétition", "Competition", "Mode", "Type Match"], default="League")
    adv_raw       = resolve_col(raw, ["Adversaire", "Club Adverse", "Equipe Adverse", "Opponent"], default="Inconnu")
    bp_raw        = resolve_col(raw, ["Buts Pour", "Buts_Pour", "BP", "Goals For"], default="0")
    bc_raw        = resolve_col(raw, ["Buts Contre", "Buts_Contre", "BC", "Goals Against"], default="0")
    res_raw       = resolve_col(raw, ["Résultat", "Resultat", "Resultat Brut"], default="")
    res_reel_raw  = resolve_col(raw, ["Résultat Réel", "Resultat Reel", "Resultat_Reel", "Résultat", "Resultat"], default="")
    joueur_raw    = resolve_col(raw, ["Joueur", "Pseudo", "Nom", "Player"], default="Inconnu")
    poste_raw     = resolve_col(raw, ["Poste", "Position", "Role"], default="Inconnu")
    src_poste_raw = resolve_col(raw, ["Source Poste", "Source_Poste", "Fiabilite Poste"], default=np.nan)
    note_raw      = resolve_col(raw, ["Note", "Rating", "Note Match"], default=np.nan)
    buts_raw      = resolve_col(raw, ["Buts", "Goals", "B"], default="0")
    pd_raw        = resolve_col(raw, ["Passes Dé", "Passes De", "Passes D", "Passes D.", "Passes Décisives", "Passes Decisives", "Assists", "PD"], default="0")
    tirs_raw      = resolve_col(raw, ["Tirs", "Shots"], default="0")
    p_reuss_raw   = resolve_col(raw, ["Passes Réussies", "Passes Reussies", "Passes_Reussies"], default=np.nan)
    p_tent_raw    = resolve_col(raw, ["Passes Tentées", "Passes Tentees", "Passes_Tentees", "Passes"], default=np.nan)
    p_pct_raw     = resolve_col(raw, ["% Passes", "Passes %", "% Passes Réussies", "Precision Passes", "Pct_Passes"], default=np.nan)
    t_reuss_raw   = resolve_col(raw, ["Tacles Réussis", "Tacles Reussis", "Tacles_Reussis"], default=np.nan)
    t_tent_raw    = resolve_col(raw, ["Tacles Tentés", "Tacles Tentes", "Tacles_Tentes", "Tacles"], default=np.nan)
    t_pct_raw     = resolve_col(raw, ["% Tacles", "Tacles %", "% Tacles Réussis", "Pct_Tacles"], default=np.nan)
    arrets_raw    = resolve_col(raw, ["Arrêts", "Arrets", "Saves"], default="0")
    mom_raw       = resolve_col(raw, ["MOM", "Homme du Match", "HDM", "MVP"], default="0")
    cr_raw        = resolve_col(raw, ["Carton Rouge", "Cartons Rouges", "Rouge", "CR", "Red Card"], default="0")

    date_num = parse_fr_num(date_raw)
    if (date_num.notna() & (date_num > 30000)).any():
        date_dt = pd.to_datetime(date_num, unit="D", origin="1899-12-30", errors="coerce")
    else:
        date_dt = pd.to_datetime(date_raw, dayfirst=True, errors="coerce")

    def parse_flag(s: pd.Series) -> pd.Series:
        low = s.astype(str).str.strip().str.lower()
        num = pd.to_numeric(low, errors="coerce")
        return np.where(
            low.isin(["1", "true", "oui", "yes", "x", "mom"]),
            1,
            np.where(num.notna() & (num > 0), num.fillna(0).astype(int), 0),
        ).astype(int)

    bp = parse_fr_num(bp_raw).round().fillna(0).astype(int)
    bc = parse_fr_num(bc_raw).round().fillna(0).astype(int)

    rr_low = res_reel_raw.astype(str).str.strip().str.lower()
    res_reel = np.select(
        [
            rr_low.str.contains(r"vict|win|^v$|^w$", regex=True),
            rr_low.str.contains(r"d[ée]f|loss|^d$|^l$", regex=True),
            rr_low.str.contains(r"nul|draw|^n$", regex=True),
            bp > bc,
            bp < bc,
        ],
        ["Victoire", "Défaite", "Nul", "Victoire", "Défaite"],
        default="Nul",
    )

    res_brut = res_raw.astype(str).str.strip()
    is_rq = res_brut.str.lower().str.contains(r"dnf|rq|rage", regex=True) & (res_reel == "Victoire")

    p_reuss = parse_fr_num(p_reuss_raw)
    p_tent  = parse_fr_num(p_tent_raw)
    p_pct   = parse_fr_num(p_pct_raw)
    if p_pct.notna().any() and p_pct.max() <= 1.01:
        p_pct = p_pct * 100
    p_pct_final = np.where(p_tent.notna() & (p_tent > 0) & p_reuss.notna(), (p_reuss / p_tent) * 100, p_pct)

    t_reuss = parse_fr_num(t_reuss_raw)
    t_tent  = parse_fr_num(t_tent_raw)
    t_pct   = parse_fr_num(t_pct_raw)
    if t_pct.notna().any() and t_pct.max() <= 1.01:
        t_pct = t_pct * 100
    t_pct_final = np.where(t_tent.notna() & (t_tent > 0) & t_reuss.notna(), (t_reuss / t_tent) * 100, t_pct)

    p_clean = poste_raw.astype(str).str.strip()
    p_low = p_clean.str.lower()
    poste_final = np.select(
        [
            p_low.str.contains(r"but|att|st|bu|ag|ad", regex=True),
            p_low.str.contains(r"mil|mc|moc|mdc|mg|md", regex=True),
            p_low.str.contains(r"gard|gk|g$|gb", regex=True),
            p_low.str.contains(r"d[ée]f|dc|dg|dd", regex=True),
        ],
        ["Buteur", "Milieu", "Gardien", "Défenseur"],
        default=np.where(p_clean.isin(["", "nan", "None"]), "Inconnu", p_clean),
    )

    op_up = opus_raw.astype(str).str.strip().str.upper()
    opus_final = np.where(op_up.str.contains("27"), "FC27", np.where(op_up.str.contains("26"), "FC26", op_up))

    tp_clean = type_raw.astype(str).str.strip()
    tp_low = tp_clean.str.lower()
    type_final = np.select(
        [tp_low.str.contains(r"play|coupe|cup", regex=True), tp_low.str.contains(r"leag|ligue|champ", regex=True)],
        ["Playoff", "League"],
        default=tp_clean,
    )

    buts = parse_fr_num(buts_raw).round().fillna(0).astype(int)
    passes_d = parse_fr_num(pd_raw).round().fillna(0).astype(int)

    df = pd.DataFrame({
        "ID_Match":       id_match_raw.astype(str).str.strip(),
        "Date":           date_dt,
        "Opus":           opus_final,
        "Type":           type_final,
        "Adversaire":     adv_raw.fillna("Club Inconnu").astype(str).str.strip().replace("", "Club Inconnu"),
        "Buts_Pour":      bp,
        "Buts_Contre":    bc,
        "Score":          bp.astype(str) + " - " + bc.astype(str),
        "Resultat_Brut":  res_brut,
        "Resultat_Reel":  res_reel,
        "Is_RageQuit":    is_rq,
        "Clean_Sheet":    (bc == 0),
        "Points":         np.select([res_reel == "Victoire", res_reel == "Nul"], [3, 1], default=0).astype(int),
        "Joueur":         rename_player_pseudo(joueur_raw),
        "Poste":          poste_final,
        "Source_Poste":   src_poste_raw.where(src_poste_raw.notna() & (src_poste_raw.astype(str).str.strip() != ""), np.nan),
        "Note":           parse_fr_num(note_raw),
        "Buts":           buts,
        "Passes_D":       passes_d,
        "GA":             buts + passes_d,
        "Tirs":           parse_fr_num(tirs_raw).round().fillna(0).astype(int),
        "Passes_Reuss":   p_reuss,
        "Passes_Tentees": p_tent,
        "Pct_Passes":     p_pct_final,
        "Tacles_Reuss":   t_reuss,
        "Tacles_Tentes":  t_tent,
        "Pct_Tacles":     t_pct_final,
        "Arrets":         parse_fr_num(arrets_raw).round().fillna(0).astype(int),
        "MOM":            parse_flag(mom_raw),
        "Carton_Rouge":   parse_flag(cr_raw),
    })

    # Regroupement intelligent en Sessions (> 6h d'écart ou changement d'opus)
    matches_meta = (
        df.groupby("ID_Match", as_index=False)
        .agg(
            Date=("Date", "min"),
            Opus=("Opus", "first"),
            Squad_Size=("Joueur", "nunique"),
            Match_Team_Note=("Note", "mean"),
        )
        .sort_values(["Date", "ID_Match"])
        .reset_index(drop=True)
    )
    gap_hours = (matches_meta["Date"] - matches_meta["Date"].shift(1)).dt.total_seconds() / 3600.0
    new_session = gap_hours.isna() | (gap_hours > 6) | (matches_meta["Opus"] != matches_meta["Opus"].shift(1))
    matches_meta["Session_Num"] = new_session.cumsum().astype(int)

    sess_labels = (
        matches_meta.groupby("Session_Num", as_index=False)
        .agg(Session_Start=("Date", "min"), Session_Opus=("Opus", "first"))
    )
    sess_labels["Session_ID"] = sess_labels["Session_Num"].apply(lambda x: f"S{x:02d}")
    sess_labels["Session_Label"] = sess_labels.apply(
        lambda r: f"{r['Session_ID']} — {fmt_fr_date(r['Session_Start'])} ({r['Session_Opus']})", axis=1
    )

    matches_meta = matches_meta.merge(
        sess_labels[["Session_Num", "Session_ID", "Session_Label", "Session_Start"]],
        on="Session_Num",
        how="left",
    )
    df = df.merge(
        matches_meta[["ID_Match", "Session_Num", "Session_ID", "Session_Label", "Session_Start", "Squad_Size", "Match_Team_Note"]],
        on="ID_Match",
        how="left",
    ).sort_values(["Date", "ID_Match", "Joueur"]).reset_index(drop=True)
    return df


FC_DATA      = load_fc_data(DATA_FILE)
ALL_OPUS     = sorted(FC_DATA["Opus"].unique().tolist())
ALL_TYPES    = sorted(FC_DATA["Type"].unique().tolist())
ALL_SESSIONS = (
    FC_DATA[["Session_Num", "Session_Label"]]
    .drop_duplicates()
    .sort_values("Session_Num", ascending=False)["Session_Label"]
    .tolist()
)
ALL_POSTES   = sorted(FC_DATA["Poste"].unique().tolist())
ALL_PLAYERS  = sorted(FC_DATA["Joueur"].unique().tolist())

METHODOLOGY_DF = pd.DataFrame({
    "Etape": [
        "1. Surveillance PC",
        "2. Déclenchement",
        "3. Scraping & Anti-blocage EA",
        "4. Synchronisation Cloud",
        "5. Nettoyage & Normalisation",
        "6. Découpage en Sessions",
        "7. Règles Métier & Granularité",
    ],
    "Phase": [
        "Collecte Locale", "Collecte Locale", "Extraction",
        "Stockage", "Préparation Python", "Modélisation Python", "Analytique Python",
    ],
    "Composant": [
        "Script résident en arrière-plan",
        "Ouverture de la page Club (10 derniers matchs)",
        "Scraper automatisé (sans API officielle)",
        "Google Sheets → ClubPro_data.csv",
        "Pipeline load_fc_data() (app.py)",
        "Clustering temporel (Session_ID)",
        "Agrégation Match vs Joueur",
    ],
    "Description": [
        "Un programme tourne en continu sur le PC et surveille les processus actifs pour détecter le lancement d'EA Sports FC 26 ou FC 27.",
        "Dès que le jeu est détecté comme actif, le programme ouvre et consulte automatiquement la page récapitulant les 10 derniers matchs du Club Pro.",
        "EA Sports ne propose aucune API publique officielle et bloque le scraping classique : le programme contourne ces restrictions pour extraire les feuilles de match collectives et individuelles.",
        "Les données extraites sont automatiquement poussées et consolidées dans un fichier Google Sheet (dédoublonnées par ID Match), puis exploitées par le dashboard.",
        "Détection auto encodage (Windows-1252 / UTF-8) et séparateur, mappage pseudos → prénoms, conversion des dates séries Excel (origine 1899-12-30) et virgules décimales.",
        "Les soirées dépassant souvent minuit, une nouvelle session est créée uniquement si plus de 6 heures séparent deux matchs consécutifs (ou en cas de changement d'opus).",
        "Séparation stricte entre niveau Match (ID_Match unique pour V/N/D, buts, clean sheets) et niveau Joueur ; reconstruction des scores, détection des Rage-Quits (Nul/DNF + Victoire) et calcul AVEC/SANS.",
    ],
    "Point_Attention": [
        "Le script doit être actif sur le PC pendant ou juste après la soirée de jeu.",
        "Fenêtre limitée aux 10 derniers matchs : les soirées de plus de 10 matchs nécessitent une collecte en cours de session.",
        "Sensible aux changements de structure web ou de protections anti-bot côté EA Sports.",
        "Vérification de l'unicité de l'ID Match pour éviter tout doublon lors d'extractions successives.",
        "Score reconstruit depuis Buts Pour / Buts Contre pour corriger les scores convertis en dates par Excel.",
        "Permet d'attribuer fidèlement un MVP par soirée réelle plutôt que par date calendaire.",
        "Fiabilité du poste tracée via Source Poste (API FC27, Fixe FC26, Gardien si Arrêts > 0, ou Estimé 50/50).",
    ],
})


# ==============================================================================
# 5. MOTEUR D'AGRÉGATION (STRICTEMENT MATCH VS JOUEUR)
# ==============================================================================

def filter_dataframes(opus, types, sessions, postes, players):
    ctx_df = FC_DATA.copy()
    if opus and opus != "Tous":
        ctx_df = ctx_df[ctx_df["Opus"] == opus]
    if not types or not sessions:
        return ctx_df.iloc[0:0], ctx_df.iloc[0:0]
    ctx_df = ctx_df[ctx_df["Type"].isin(types) & ctx_df["Session_Label"].isin(sessions)]

    if not postes or not players or ctx_df.empty:
        return ctx_df, ctx_df.iloc[0:0]
    flt_df = ctx_df[ctx_df["Poste"].isin(postes) & ctx_df["Joueur"].isin(players)]
    return ctx_df, flt_df


def get_matches_df(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[
            "ID_Match", "Date", "Opus", "Type", "Adversaire", "Buts_Pour", "Buts_Contre",
            "Score", "Resultat_Reel", "Is_RageQuit", "Clean_Sheet", "Points",
            "Session_Num", "Session_ID", "Session_Label", "Session_Start",
            "Squad_Size", "Match_Team_Note", "MOM_Player",
        ])

    mom_map = (
        df[df["MOM"] > 0]
        .groupby("ID_Match")["Joueur"]
        .apply(lambda s: ", ".join(dict.fromkeys(s.tolist())))
    )
    m = (
        df.groupby("ID_Match", as_index=False)
        .agg(
            Date=("Date", "first"),
            Opus=("Opus", "first"),
            Type=("Type", "first"),
            Adversaire=("Adversaire", "first"),
            Buts_Pour=("Buts_Pour", "first"),
            Buts_Contre=("Buts_Contre", "first"),
            Score=("Score", "first"),
            Resultat_Reel=("Resultat_Reel", "first"),
            Is_RageQuit=("Is_RageQuit", "any"),
            Clean_Sheet=("Clean_Sheet", "first"),
            Points=("Points", "first"),
            Session_Num=("Session_Num", "first"),
            Session_ID=("Session_ID", "first"),
            Session_Label=("Session_Label", "first"),
            Session_Start=("Session_Start", "first"),
            Squad_Size=("Squad_Size", "first"),
            Match_Team_Note=("Match_Team_Note", "first"),
        )
        .sort_values(["Date", "ID_Match"])
        .reset_index(drop=True)
    )
    m["MOM_Player"] = m["ID_Match"].map(mom_map).fillna("—")
    return m


def compute_streaks(results_list) -> dict:
    if len(results_list) == 0:
        return {"current": "—", "max_win": 0, "max_unbeaten": 0, "max_loss": 0}
    runs = []
    for r in results_list:
        if runs and runs[-1][0] == r:
            runs[-1][1] += 1
        else:
            runs.append([r, 1])
    last_val, last_len = runs[-1]
    code = {"Victoire": "V", "Nul": "N", "Défaite": "D"}.get(last_val, "?")

    max_win = max((cnt for val, cnt in runs if val == "Victoire"), default=0)
    max_loss = max((cnt for val, cnt in runs if val == "Défaite"), default=0)

    max_unb, cur_unb = 0, 0
    for r in results_list:
        if r in ("Victoire", "Nul"):
            cur_unb += 1
            max_unb = max(max_unb, cur_unb)
        else:
            cur_unb = 0
    return {
        "current": f"{last_len} {code}",
        "max_win": int(max_win),
        "max_unbeaten": int(max_unb),
        "max_loss": int(max_loss),
    }


def compute_collective_kpis(m: pd.DataFrame) -> dict:
    n = len(m)
    if n == 0:
        return {
            "matchs": 0, "v": 0, "n": 0, "d": 0, "winrate": 0.0, "ppm": 0.0,
            "bp": 0, "bc": 0, "diff": 0, "bpm": 0.0, "bcm": 0.0,
            "note_moy": np.nan, "cs": 0, "cs_pct": 0.0, "rq": 0,
            "streaks": compute_streaks([]),
        }
    v  = int((m["Resultat_Reel"] == "Victoire").sum())
    nu = int((m["Resultat_Reel"] == "Nul").sum())
    d  = int((m["Resultat_Reel"] == "Défaite").sum())
    bp = int(m["Buts_Pour"].sum())
    bc = int(m["Buts_Contre"].sum())
    cs = int(m["Clean_Sheet"].sum())
    rq = int(m["Is_RageQuit"].sum())
    return {
        "matchs": n, "v": v, "n": nu, "d": d,
        "winrate": safe_div(v, n, 100.0),
        "ppm": safe_div(m["Points"].sum(), n),
        "bp": bp, "bc": bc, "diff": bp - bc,
        "bpm": safe_div(bp, n), "bcm": safe_div(bc, n),
        "note_moy": float(m["Match_Team_Note"].mean()) if m["Match_Team_Note"].notna().any() else np.nan,
        "cs": cs, "cs_pct": safe_div(cs, n, 100.0), "rq": rq,
        "streaks": compute_streaks(m["Resultat_Reel"].tolist()),
    }


def compute_player_summary(df: pd.DataFrame, context_matches: pd.DataFrame = None) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    if context_matches is None:
        context_matches = get_matches_df(df)

    rows = []
    for p, grp in df.groupby("Joueur"):
        mj = grp["ID_Match"].nunique()
        vic = int((grp["Resultat_Reel"] == "Victoire").sum())
        buts = int(grp["Buts"].sum())
        pd_tot = int(grp["Passes_D"].sum())
        ga = int(grp["GA"].sum())
        tirs = int(grp["Tirs"].sum())
        arrets = int(grp["Arrets"].sum())
        mom = int(grp["MOM"].sum())
        rouges = int(grp["Carton_Rouge"].sum())
        team_buts = int(grp["Buts_Pour"].sum())

        pt = grp["Passes_Tentees"].sum(min_count=1)
        pr = grp["Passes_Reuss"].sum(min_count=1)
        pct_passes = safe_div(pr, pt, 100.0, np.nan) if (pd.notna(pt) and pt > 0) else grp["Pct_Passes"].mean()

        tt = grp["Tacles_Tentes"].sum(min_count=1)
        tr = grp["Tacles_Reuss"].sum(min_count=1)
        pct_tacles = safe_div(tr, tt, 100.0, np.nan) if (pd.notna(tt) and tt > 0) else grp["Pct_Tacles"].mean()

        notes = grp["Note"].dropna()
        note_moy = float(notes.mean()) if len(notes) > 0 else np.nan
        note_sd  = float(notes.std(ddof=1)) if len(notes) >= 2 else 0.0

        m_with = set(grp["ID_Match"].unique())
        w_df  = context_matches[context_matches["ID_Match"].isin(m_with)]
        wo_df = context_matches[~context_matches["ID_Match"].isin(m_with)]
        wr_w  = safe_div((w_df["Resultat_Reel"] == "Victoire").sum(), len(w_df), 100.0, np.nan)
        wr_wo = safe_div((wo_df["Resultat_Reel"] == "Victoire").sum(), len(wo_df), 100.0, np.nan)
        delta = (wr_w - wr_wo) if (pd.notna(wr_w) and pd.notna(wr_wo)) else np.nan

        rows.append({
            "Joueur": p,
            "Matchs": mj,
            "Victoires": vic,
            "Winrate": safe_div(vic, mj, 100.0),
            "Note_Moy": note_moy,
            "Note_SD": note_sd,
            "Buts": buts,
            "Passes_D": pd_tot,
            "GA": ga,
            "Buts_PM": safe_div(buts, mj),
            "PD_PM": safe_div(pd_tot, mj),
            "GA_PM": safe_div(ga, mj),
            "Implication": safe_div(ga, team_buts, 100.0),
            "Tirs": tirs,
            "Efficacite": safe_div(buts, tirs, 100.0),
            "Pct_Passes": pct_passes,
            "Pct_Tacles": pct_tacles,
            "Arrets": arrets,
            "Arrets_PM": safe_div(arrets, mj),
            "MOM": mom,
            "MOM_Pct": safe_div(mom, mj, 100.0),
            "Rouges": rouges,
            "Poste_Maj": grp["Poste"].value_counts().index[0],
            "Nb_Postes": grp["Poste"].nunique(),
            "WR_Avec": wr_w,
            "WR_Sans": wr_wo,
            "Matchs_Sans": len(wo_df),
            "Impact_Delta": delta,
        })
    return pd.DataFrame(rows).sort_values("Note_Moy", ascending=False).reset_index(drop=True)


def compute_radar_scores(st: pd.DataFrame) -> pd.DataFrame:
    if st.empty:
        return st
    df = st.copy()

    def norm_0_100(s: pd.Series, invert=False):
        x = s.fillna(0.0).astype(float)
        rng = x.max() - x.min()
        if rng == 0:
            return pd.Series([65.0] * len(x), index=x.index)
        scaled = 20.0 + 80.0 * (x - x.min()) / rng
        return (120.0 - scaled if invert else scaled).round(1)

    df["R_Attaque"]    = norm_0_100(df["Buts_PM"] * 0.7 + (df["Efficacite"] / 100.0) * 0.3)
    df["R_Creation"]   = norm_0_100(df["PD_PM"] * 0.6 + (df["Implication"] / 100.0) * 0.4)
    df["R_Passing"]    = norm_0_100(df["Pct_Passes"].fillna(50.0))
    df["R_Defense"]    = norm_0_100(df["Pct_Tacles"].fillna(40.0) + df["Arrets_PM"] * 10.0)
    df["R_Impact"]     = norm_0_100(df["Note_Moy"].fillna(6.0) * 10.0 + df["MOM_Pct"] * 0.2)
    df["R_Discipline"] = norm_0_100(df["Rouges"] / df["Matchs"].replace(0, np.nan), invert=True)
    return df


def compute_duos(df: pd.DataFrame) -> pd.DataFrame:
    players = sorted(df["Joueur"].unique().tolist())
    if len(players) < 2:
        return pd.DataFrame()
    m_all = get_matches_df(df).set_index("ID_Match")
    p_matches = {p: set(df.loc[df["Joueur"] == p, "ID_Match"]) for p in players}
    rows = []
    for p1 in players:
        for p2 in players:
            if p1 == p2:
                continue
            common = p_matches[p1].intersection(p_matches[p2])
            if not common:
                continue
            sub_m = m_all.loc[list(common)]
            sub_p = df[(df["ID_Match"].isin(common)) & (df["Joueur"].isin([p1, p2]))]
            rows.append({
                "P1": p1,
                "P2": p2,
                "Matchs": len(sub_m),
                "Winrate": round(safe_div((sub_m["Resultat_Reel"] == "Victoire").sum(), len(sub_m), 100.0), 1),
                "BPM": round(safe_div(sub_m["Buts_Pour"].sum(), len(sub_m)), 2),
                "Note_Duo": round(float(sub_p["Note"].mean()), 2) if sub_p["Note"].notna().any() else np.nan,
            })
    return pd.DataFrame(rows)


def build_styled_table(headers, rows_html):
    return html.Div(
        html.Table(
            [
                html.Thead(html.Tr([html.Th(h, className=cls) for h, cls in headers])),
                html.Tbody(rows_html),
            ],
            className="fc-data-table",
        ),
        className="table-responsive",
    )


# ==============================================================================
# 6. INITIALISATION DE L'APPLICATION DASH & LAYOUT (7 ONGLETS)
# ==============================================================================

EXTERNAL_STYLESHEETS = [
    dbc.themes.BOOTSTRAP,
    dbc.icons.BOOTSTRAP,
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap",
]

app = Dash(
    __name__,
    external_stylesheets=EXTERNAL_STYLESHEETS,
    suppress_callback_exceptions=True,
    title=f"{CLUB_NAME} — Analytics",
)
server = app.server  # Nécessaire pour le déploiement en ligne (Gunicorn / Render)

NAV_TABS = [
    ("tab_hq",       "Club HQ",               "bi-speedometer2"),
    ("tab_player",   "Scouting Joueur",       "bi-person-vcard"),
    ("tab_compare",  "Comparateur & Duos",    "bi-intersect"),
    ("tab_roles",    "Analyse Postes",        "bi-diagram-3"),
    ("tab_sessions", "Sessions",              "bi-calendar-week"),
    ("tab_hof",      "Adversaires & Records", "bi-trophy"),
    ("tab_method",   "Méthodologie",          "bi-journal-code"),
]


def make_navbar():
    nav_buttons = [
        html.Button(
            [html.I(className=f"bi {ico}"), html.Span(label)],
            id=f"nav-{tab_id}",
            n_clicks=0,
            className="nav-link fc-nav-btn" + (" active" if tab_id == "tab_hq" else ""),
        )
        for tab_id, label, ico in NAV_TABS
    ]
    return html.Nav(
        html.Div(
            [
                html.Div(
                    [
                        render_club_logo(size=34, class_name="nav-club-logo"),
                        html.Div(
                            [
                                html.Span(CLUB_NAME, className="brand-name"),
                                html.Span("FC26 × FC27", className="brand-badge"),
                            ],
                            className="brand-text",
                        ),
                    ],
                    className="brand-title-wrap",
                ),
                html.Div(nav_buttons, className="navbar-nav flex-row flex-wrap gap-1"),
                html.Button(
                    [html.I(className="bi bi-sun-fill", id="theme-icon"), html.Span("Mode Jour", id="theme-label")],
                    id="btn-theme-toggle",
                    n_clicks=0,
                    className="btn-theme-toggle ms-auto",
                ),
            ],
            className="container-fluid d-flex flex-wrap align-items-center gap-3",
        ),
        className="navbar sticky-top",
    )


def make_filter_bar():
    return html.Div(
        html.Div(
            [
                html.Div(
                    [
                        html.Span("OPUS", className="filter-label"),
                        dbc.RadioItems(
                            id="f-opus",
                            options=[{"label": x, "value": x} for x in ["Tous"] + ALL_OPUS],
                            value="Tous",
                            inline=True,
                            className="fc-pill-group",
                            inputClassName="btn-check",
                            labelClassName="btn btn-sm btn-fc-pill",
                            labelCheckedClassName="active",
                        ),
                    ],
                    className="filter-item filter-opus",
                ),
                html.Div(
                    [
                        html.Span("COMPÉTITION", className="filter-label"),
                        dcc.Dropdown(
                            id="f-type",
                            options=[{"label": t, "value": t} for t in ALL_TYPES],
                            value=ALL_TYPES,
                            multi=True,
                            placeholder="Toutes",
                            className="fc-dropdown",
                        ),
                    ],
                    className="filter-item",
                ),
                html.Div(
                    [
                        html.Span("SESSIONS", className="filter-label"),
                        dcc.Dropdown(
                            id="f-sessions",
                            options=[{"label": s, "value": s} for s in ALL_SESSIONS],
                            value=ALL_SESSIONS,
                            multi=True,
                            placeholder="Toutes les sessions",
                            className="fc-dropdown",
                        ),
                    ],
                    className="filter-item filter-wide",
                ),
                html.Div(
                    [
                        html.Span("POSTES", className="filter-label"),
                        dcc.Dropdown(
                            id="f-postes",
                            options=[{"label": p, "value": p} for p in ALL_POSTES],
                            value=ALL_POSTES,
                            multi=True,
                            placeholder="Tous postes",
                            className="fc-dropdown",
                        ),
                    ],
                    className="filter-item",
                ),
                html.Div(
                    [
                        html.Span("JOUEURS", className="filter-label"),
                        dcc.Dropdown(
                            id="f-players",
                            options=[{"label": p, "value": p} for p in ALL_PLAYERS],
                            value=ALL_PLAYERS,
                            multi=True,
                            placeholder="Tous joueurs",
                            className="fc-dropdown",
                        ),
                    ],
                    className="filter-item filter-wide",
                ),
                html.Div(
                    html.Button(
                        [html.I(className="bi bi-arrow-counterclockwise me-1"), "Réinitialiser"],
                        id="btn-reset-filters",
                        n_clicks=0,
                        className="btn-reset-pill",
                    ),
                    className="filter-reset-wrap",
                ),
            ],
            className="filter-bar-inner",
        ),
        className="global-filter-bar",
    )


# --- Onglet 1 : Club HQ ---
tab_hq_layout = html.Div(
    [
        html.Div(id="hq-hero"),
        html.Div(id="hq-kpi-grid", className="mt-3"),
        html.Div(
            [
                html.Div(
                    [
                        html.Div([
                            html.H5("Forme Récente", className="fc-card-title"),
                            html.Span("Survole un match pour le détail (score, adversaire, session)", className="fc-card-sub"),
                        ]),
                        html.Div(id="hq-streak-badges"),
                    ],
                    className="fc-card-header flex-wrap gap-2",
                ),
                html.Div(id="hq-form-ribbon"),
            ],
            className="fc-card mt-3",
        ),
        html.Div(
            [
                html.Div(
                    html.Div([
                        html.H5("Dynamique de Saison", className="fc-card-title"),
                        html.Span("Note moyenne d'équipe par session et winrate cumulé", className="fc-card-sub"),
                    ]),
                    className="fc-card-header",
                ),
                make_graph("hq-trend-chart", 300),
            ],
            className="fc-card mt-3",
        ),
        dbc.Row(
            [
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("Duel FC26 vs FC27", className="fc-card-title"),
                                    html.Span("Évolution collective et comparative par opus", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            html.Div(id="hq-opus-duel"),
                            html.Div(make_graph("hq-opus-player-chart", 250), className="mt-3"),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=7, className="mb-3",
                ),
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("League vs Playoff", className="fc-card-title"),
                                    html.Span("Performance sous pression en Playoff vs Championnat", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            html.Div(id="hq-comp-duel"),
                            html.Div(make_graph("hq-comp-chart", 250), className="mt-3"),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=5, className="mb-3",
                ),
            ],
            className="mt-3",
        ),
    ],
    id="pane-tab_hq",
    className="page-shell",
)

# --- Onglet 2 : Scouting Joueur ---
tab_player_layout = html.Div(
    [
        html.Div(
            [
                html.Span("SÉLECTIONNER UN JOUEUR", className="filter-label"),
                dbc.RadioItems(
                    id="sel-player-profile",
                    options=[{"label": p, "value": p} for p in ALL_PLAYERS],
                    value=ALL_PLAYERS[0],
                    inline=True,
                    className="fc-pill-group",
                    inputClassName="btn-check",
                    labelClassName="btn btn-sm btn-fc-pill",
                    labelCheckedClassName="active",
                ),
            ],
            className="player-selector-bar",
        ),
        html.Div(id="player-hero-card"),
        dbc.Row(
            [
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("Radar de Profil", className="fc-card-title"),
                                    html.Span("Normalisé sur 100 par rapport à l'effectif filtré", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            make_graph("player-radar-chart", 330),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=5, className="mb-3",
                ),
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("Impact Collectif & Statistiques Détaillées", className="fc-card-title"),
                                    html.Span("Influence sur les résultats AVEC vs SANS le joueur", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            html.Div(id="player-impact-kpis"),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=7, className="mb-3",
                ),
            ],
            className="mt-3",
        ),
        dbc.Row(
            [
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("Évolution par Session", className="fc-card-title"),
                                    html.Span("Note moyenne et contributions décisives (Buts + Passes D)", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            make_graph("player-evolution-chart", 290),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=8, className="mb-3",
                ),
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("Records & Répartition Postes", className="fc-card-title"),
                                    html.Span("Pics sur un match et polyvalence", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            html.Div(id="player-records-positions"),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=4, className="mb-3",
                ),
            ],
            className="mt-2",
        ),
    ],
    id="pane-tab_player",
    className="page-shell",
    style={"display": "none"},
)

# --- Onglet 3 : Comparateur & Duos ---
tab_compare_layout = html.Div(
    [
        html.Div(
            [
                html.Div(
                    [
                        html.Div([
                            html.H5("Face-à-Face (2 à 4 Joueurs)", className="fc-card-title"),
                            html.Span("Comparaison directe avec mise en évidence du leader par statistique", className="fc-card-sub"),
                        ]),
                        html.Div(
                            dcc.Dropdown(
                                id="comp-players",
                                options=[{"label": p, "value": p} for p in ALL_PLAYERS],
                                value=ALL_PLAYERS[: min(2, len(ALL_PLAYERS))],
                                multi=True,
                                placeholder="Choisir 2 à 4 joueurs",
                                className="fc-dropdown",
                            ),
                            style={"minWidth": "300px"},
                        ),
                    ],
                    className="fc-card-header flex-wrap gap-2",
                ),
                html.Div(id="comp-cards-row"),
                dbc.Row(
                    [
                        dbc.Col(make_graph("comp-radar-chart", 340), lg=5),
                        dbc.Col(html.Div(id="comp-stat-table"), lg=7),
                    ],
                    className="mt-3 align-items-center",
                ),
            ],
            className="fc-card",
        ),
        html.Div(
            [
                html.Div(
                    [
                        html.Div([
                            html.H5("Leaderboards de l'Effectif", className="fc-card-title"),
                            html.Span("Classement complet triable avec seuil minimal de matchs", className="fc-card-sub"),
                        ]),
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Span("TRIER PAR", className="filter-label"),
                                        dcc.Dropdown(
                                            id="lb-sort-col",
                                            options=[
                                                {"label": "Note Moyenne", "value": "Note_Moy"},
                                                {"label": "Winrate (%)", "value": "Winrate"},
                                                {"label": "Buts", "value": "Buts"},
                                                {"label": "Passes D", "value": "Passes_D"},
                                                {"label": "G+A", "value": "GA"},
                                                {"label": "Implication (%)", "value": "Implication"},
                                                {"label": "Taux MOM (%)", "value": "MOM_Pct"},
                                                {"label": "Impact Avec/Sans", "value": "Impact_Delta"},
                                                {"label": "Matchs Joués", "value": "Matchs"},
                                            ],
                                            value="Note_Moy",
                                            clearable=False,
                                            className="fc-dropdown",
                                        ),
                                    ],
                                    style={"minWidth": "175px"},
                                ),
                                html.Div(
                                    [
                                        html.Span(id="lb-min-label", children="MIN. MATCHS : 1", className="filter-label"),
                                        dcc.Slider(
                                            id="lb-min-matches",
                                            min=1,
                                            max=max(1, int(FC_DATA.groupby("Joueur")["ID_Match"].nunique().max())),
                                            value=1, step=1, marks=None,
                                            tooltip={"placement": "bottom", "always_visible": False},
                                        ),
                                    ],
                                    style={"minWidth": "190px"},
                                ),
                            ],
                            className="d-flex flex-wrap align-items-center gap-3",
                        ),
                    ],
                    className="fc-card-header flex-wrap gap-2",
                ),
                html.Div(id="leaderboard-table"),
            ],
            className="fc-card mt-3",
        ),
        dbc.Row(
            [
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("Matrice des Synergies (Duos)", className="fc-card-title"),
                                    html.Span("Taux de victoire (%) lorsque deux joueurs sont alignés ensemble", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            make_graph("synergy-heatmap", 370),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=7, className="mb-3",
                ),
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("Impact Taille de l'Escouade", className="fc-card-title"),
                                    html.Span("Winrate et buts/match selon le nombre de joueurs présents", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            make_graph("squad-size-chart", 370),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=5, className="mb-3",
                ),
            ],
            className="mt-3",
        ),
    ],
    id="pane-tab_compare",
    className="page-shell",
    style={"display": "none"},
)

# --- Onglet 4 : Analyse Postes ---
tab_roles_layout = html.Div(
    [
        html.Div(id="roles-overview-cards"),
        dbc.Row(
            [
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Div([
                                        html.H5("Classement par Poste", className="fc-card-title"),
                                        html.Span("Qui domine chaque secteur de jeu ?", className="fc-card-sub"),
                                    ]),
                                    dbc.RadioItems(
                                        id="sel-role-rank",
                                        options=[{"label": p, "value": p} for p in ALL_POSTES],
                                        value=ALL_POSTES[0],
                                        inline=True,
                                        className="fc-pill-group",
                                        inputClassName="btn-check",
                                        labelClassName="btn btn-sm btn-fc-pill",
                                        labelCheckedClassName="active",
                                    ),
                                ],
                                className="fc-card-header flex-wrap gap-2",
                            ),
                            html.Div(id="role-ranking-table"),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=7, className="mb-3",
                ),
                dbc.Col(
                    html.Div(
                        [
                            html.Div(
                                html.Div([
                                    html.H5("Indice de Polyvalence", className="fc-card-title"),
                                    html.Span("Répartition des matchs par poste pour chaque joueur", className="fc-card-sub"),
                                ]),
                                className="fc-card-header",
                            ),
                            make_graph("role-polyvalence-chart", 340),
                        ],
                        className="fc-card h-100",
                    ),
                    lg=5, className="mb-3",
                ),
            ],
            className="mt-3",
        ),
    ],
    id="pane-tab_roles",
    className="page-shell",
    style={"display": "none"},
)

# --- Onglet 5 : Sessions ---
tab_sessions_layout = html.Div(
    [
        html.Div(
            [
                html.Div(
                    html.Div([
                        html.H5("Panorama des Soirées", className="fc-card-title"),
                        html.Span("Comparatif global de toutes les sessions (meilleures et pires soirées)", className="fc-card-sub"),
                    ]),
                    className="fc-card-header",
                ),
                make_graph("sessions-overview-chart", 250),
            ],
            className="fc-card",
        ),
        html.Div(
            [
                html.Div(
                    [
                        html.Div([
                            html.H5("Récapitulatif de Soirée", className="fc-card-title"),
                            html.Span("Bilan, MVP de la session, déroulé match par match et stats individuelles", className="fc-card-sub"),
                        ]),
                        html.Div(
                            dcc.Dropdown(
                                id="sel-session-detail",
                                options=[{"label": s, "value": s} for s in ALL_SESSIONS],
                                value=ALL_SESSIONS[0] if ALL_SESSIONS else None,
                                clearable=False,
                                className="fc-dropdown",
                            ),
                            style={"minWidth": "280px"},
                        ),
                    ],
                    className="fc-card-header flex-wrap gap-2",
                ),
                html.Div(id="session-recap-banner"),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.H6("Déroulé Chronologique des Matchs", className="sub-section-title"),
                                html.Div(id="session-matches-table"),
                            ],
                            lg=7, className="mb-3",
                        ),
                        dbc.Col(
                            [
                                html.H6("Feuille de Stats de la Soirée", className="sub-section-title"),
                                html.Div(id="session-players-table"),
                            ],
                            lg=5, className="mb-3",
                        ),
                    ],
                    className="mt-3",
                ),
            ],
            className="fc-card mt-3",
        ),
    ],
    id="pane-tab_sessions",
    className="page-shell",
    style={"display": "none"},
)

# --- Onglet 6 : Adversaires & Records ---
tab_hof_layout = html.Div(
    [
        html.Div(
            [
                html.Div(
                    [
                        html.Div([
                            html.H5("Hall of Fame & Records du Club", className="fc-card-title"),
                            html.Span("Performances légendaires, séries et statistiques insolites", className="fc-card-sub"),
                        ]),
                        html.Button(
                            [html.I(className="bi bi-download me-2"), "Exporter CSV propre"],
                            id="btn-dl-filtered-csv",
                            n_clicks=0,
                            className="btn-export-pill",
                        ),
                    ],
                    className="fc-card-header flex-wrap gap-2",
                ),
                html.Div(id="hof-cards-grid"),
            ],
            className="fc-card",
        ),
        html.Div(id="rivals-highlights"),
        html.Div(
            [
                html.Div(
                    [
                        html.Div([
                            html.H5("Historique contre les Clubs Adverses", className="fc-card-title"),
                            html.Span("Bilan complet par adversaire avec mise en évidence des rivalités récurrentes", className="fc-card-sub"),
                        ]),
                        html.Div(
                            [
                                dbc.Input(
                                    id="opp-search",
                                    type="text",
                                    placeholder="Rechercher un club...",
                                    className="fc-search-input",
                                    style={"width": "210px"},
                                ),
                                dbc.Switch(
                                    id="only-multi-rivals",
                                    label="Rivalités uniquement (≥ 2 matchs)",
                                    value=False,
                                    className="mb-0",
                                ),
                            ],
                            className="d-flex flex-wrap align-items-center gap-3",
                        ),
                    ],
                    className="fc-card-header flex-wrap gap-2",
                ),
                html.Div(id="opponents-table"),
            ],
            className="fc-card mt-3",
        ),
    ],
    id="pane-tab_hof",
    className="page-shell",
    style={"display": "none"},
)

# --- Onglet 7 : Méthodologie ---
tab_method_layout = html.Div(
    [
        html.Div(
            html.Div(
                [
                    html.Div([
                        html.Span("ARCHITECTURE DATA & COLLECTE AUTOMATISÉE", className="filter-label text-cyan"),
                        html.H3("Méthodologie de Récolte & Traitement", className="hero-title mt-1"),
                        html.P(
                            "Comment les données de nos sessions Club Pro (EA Sports FC 26 & FC 27) sont captées automatiquement sans API officielle EA, synchronisées sur Google Sheets puis nettoyées dans ce dashboard.",
                            className="fc-card-sub mb-0 mt-1",
                        ),
                    ]),
                    html.Div(
                        [
                            html.Button(
                                [html.I(className="bi bi-download me-2"), "Exporter la méthode (CSV)"],
                                id="btn-dl-methodology-csv",
                                n_clicks=0,
                                className="btn-export-pill",
                            ),
                            html.Button(
                                [html.I(className="bi bi-file-earmark-spreadsheet me-2"), "Exporter les données (CSV)"],
                                id="btn-dl-filtered-csv-method",
                                n_clicks=0,
                                className="btn-export-pill",
                            ),
                        ],
                        className="d-flex flex-wrap gap-2",
                    ),
                ],
                className="fc-card-header flex-wrap gap-3 mb-0",
            ),
            className="fc-card method-hero",
        ),
        html.Div(
            [
                html.Div(
                    html.Div([
                        html.H5("Pipeline de Bout en Bout", className="fc-card-title"),
                        html.Span("Du lancement du jeu sur PC jusqu'aux indicateurs analytiques", className="fc-card-sub"),
                    ]),
                    className="fc-card-header",
                ),
                html.Div(
                    [
                        html.Div([
                            html.Div([html.Span("01", className="step-num-badge"), html.I(className="bi bi-pc-display text-cyan")], className="step-head"),
                            html.H6("Détection du jeu", className="step-title"),
                            html.P("Un programme résident tourne sur le PC et détecte automatiquement le lancement d'EA Sports FC 26 ou FC 27.", className="step-desc"),
                        ], className="method-step-card"),
                        html.Div([
                            html.Div([html.Span("02", className="step-num-badge"), html.I(className="bi bi-window-stack text-cyan")], className="step-head"),
                            html.H6("Page des 10 matchs", className="step-title"),
                            html.P("Une fois le jeu détecté, le script ouvre automatiquement la page listant les 10 derniers matchs disputés par le club.", className="step-desc"),
                        ], className="method-step-card"),
                        html.Div([
                            html.Div([html.Span("03", className="step-num-badge"), html.I(className="bi bi-shield-lock text-draw")], className="step-head"),
                            html.H6("Scraping anti-blocage", className="step-title"),
                            html.P("EA ne fournissant pas d'API publique et bloquant le scraping standard, le script contourne ces sécurités pour extraire les stats matchs et joueurs.", className="step-desc"),
                        ], className="method-step-card"),
                        html.Div([
                            html.Div([html.Span("04", className="step-num-badge"), html.I(className="bi bi-file-earmark-spreadsheet text-win")], className="step-head"),
                            html.H6("Envoi Google Sheets", className="step-title"),
                            html.P("Les matchs extraits sont dédoublonnés par ID Match et envoyés automatiquement vers un Google Sheet centralisé.", className="step-desc"),
                        ], className="method-step-card"),
                        html.Div([
                            html.Div([html.Span("05", className="step-num-badge"), html.I(className="bi bi-sliders text-cyan")], className="step-head"),
                            html.H6("Nettoyage Python Dash", className="step-title"),
                            html.P("Dates Excel converties, sessions groupées (> 6h), pseudos renommés, scores reconstruits et Rage-Quits détectés automatiquement.", className="step-desc"),
                        ], className="method-step-card"),
                    ],
                    className="method-pipeline",
                ),
            ],
            className="fc-card mt-3",
        ),
        dbc.Row(
            [
                dbc.Col(html.Div([
                    html.Span("CONTRAINTE EA SPORTS", className="kpi-label text-draw"),
                    html.Div("Aucune API publique & anti-bot", className="hl-val"),
                    html.P("EA Sports limite l'accès programmatique aux données Club Pro. La collecte repose sur une extraction simulant un comportement réel, sujette aux évolutions techniques d'EA.", className="kpi-foot mb-0"),
                ], className="fc-card highlight-box border-draw h-100"), md=4, className="mb-3"),
                dbc.Col(html.Div([
                    html.Span("FENÊTRE DE CAPTURE", className="kpi-label text-cyan"),
                    html.Div("Historique glissant de 10 matchs", className="hl-val"),
                    html.P("La source n'exposant que les 10 derniers matchs, la détection automatique au lancement du jeu garantit de capturer chaque soirée au fil de l'eau sans perte d'historique.", className="kpi-foot mb-0"),
                ], className="fc-card highlight-box border-cyan h-100"), md=4, className="mb-3"),
                dbc.Col(html.Div([
                    html.Span("FIABILITÉ & CONTRÔLES", className="kpi-label text-win"),
                    html.Div("Traçabilité & Granularité stricte", className="hl-val"),
                    html.P("Les bilans collectifs agrègent strictement par ID Match unique. La provenance du poste (API FC27, Fixe FC26, Arrêts > 0 ou Estimé 50/50) est conservée et affichée.", className="kpi-foot mb-0"),
                ], className="fc-card highlight-box border-win h-100"), md=4, className="mb-3"),
            ],
            className="mt-3",
        ),
        html.Div(
            [
                html.Div(
                    html.Div([
                        html.H5("Détail des Étapes & Règles (Aperçu de l'export CSV)", className="fc-card-title"),
                        html.Span("Contenu exact téléchargé via le bouton « Exporter la méthode (CSV) »", className="fc-card-sub"),
                    ]),
                    className="fc-card-header",
                ),
                build_styled_table(
                    [
                        ("Étape", ""), ("Phase", "text-center"), ("Composant", ""),
                        ("Fonctionnement", ""), ("Point d'attention / Limite", ""),
                    ],
                    [
                        html.Tr([
                            html.Td(r["Etape"], className="fw-bold"),
                            html.Td(html.Span(r["Phase"], className="meta-pill"), className="text-center"),
                            html.Td(r["Composant"], className="fw-semibold"),
                            html.Td(r["Description"]),
                            html.Td(r["Point_Attention"], className="text-muted"),
                        ])
                        for _, r in METHODOLOGY_DF.iterrows()
                    ],
                ),
            ],
            className="fc-card mt-2",
        ),
    ],
    id="pane-tab_method",
    className="page-shell",
    style={"display": "none"},
)

app.layout = html.Div([
    dcc.Store(id="theme-store", data=False),
    dcc.Store(id="active-tab", data="tab_hq"),
    dcc.Download(id="dl-filtered-csv"),
    dcc.Download(id="dl-methodology-csv"),
    dcc.Download(id="dl-filtered-csv-method"),
    html.Div(id="theme-dummy", style={"display": "none"}),
    html.Div(id="resize-dummy", style={"display": "none"}),
    make_navbar(),
    make_filter_bar(),
    tab_hq_layout,
    tab_player_layout,
    tab_compare_layout,
    tab_roles_layout,
    tab_sessions_layout,
    tab_hof_layout,
    tab_method_layout,
])


# ==============================================================================
# 7. CALLBACKS NAVIGATION, THÈME JOUR/NUIT & RÉINITIALISATION
# ==============================================================================

@app.callback(
    Output("active-tab", "data"),
    [Input(f"nav-{tid}", "n_clicks") for tid, _, _ in NAV_TABS],
    prevent_initial_call=True,
)
def switch_active_tab(*_):
    trig = ctx.triggered_id
    if trig and trig.startswith("nav-"):
        return trig.replace("nav-", "")
    return no_update


@app.callback(
    [Output(f"pane-{tid}", "style") for tid, _, _ in NAV_TABS]
    + [Output(f"nav-{tid}", "className") for tid, _, _ in NAV_TABS],
    Input("active-tab", "data"),
)
def update_visible_pane(active):
    styles = [{"display": "block"} if tid == active else {"display": "none"} for tid, _, _ in NAV_TABS]
    classes = ["nav-link fc-nav-btn active" if tid == active else "nav-link fc-nav-btn" for tid, _, _ in NAV_TABS]
    return styles + classes


# Déclenche un redimensionnement propre de Plotly à chaque changement d'onglet
app.clientside_callback(
    """
    function(activeTab) {
        function resizeVisible() {
            document.querySelectorAll('.js-plotly-plot').forEach(function(el) {
                if (el.offsetWidth > 0 && window.Plotly) {
                    window.Plotly.Plots.resize(el);
                }
            });
            window.dispatchEvent(new Event('resize'));
        }
        setTimeout(resizeVisible, 80);
        setTimeout(resizeVisible, 300);
        return activeTab;
    }
    """,
    Output("resize-dummy", "children"),
    Input("active-tab", "data"),
)


@app.callback(
    Output("theme-store", "data"),
    Output("theme-label", "children"),
    Output("theme-icon", "className"),
    Input("btn-theme-toggle", "n_clicks"),
    State("theme-store", "data"),
    prevent_initial_call=True,
)
def toggle_theme(_, is_light):
    new_light = not bool(is_light)
    return (
        new_light,
        "Mode Nuit" if new_light else "Mode Jour",
        "bi bi-moon-stars-fill" if new_light else "bi bi-sun-fill",
    )


app.clientside_callback(
    """
    function(isLight) {
        document.body.classList.toggle('light-mode', Boolean(isLight));
        return '';
    }
    """,
    Output("theme-dummy", "children"),
    Input("theme-store", "data"),
)


@app.callback(
    Output("f-opus", "value"),
    Output("f-type", "value"),
    Output("f-sessions", "value"),
    Output("f-postes", "value"),
    Output("f-players", "value"),
    Input("btn-reset-filters", "n_clicks"),
    prevent_initial_call=True,
)
def reset_filters(_):
    return "Tous", ALL_TYPES, ALL_SESSIONS, ALL_POSTES, ALL_PLAYERS


# ==============================================================================
# 8. CALLBACK ONGLET 1 : CLUB HQ
# ==============================================================================

GLOBAL_FILTER_INPUTS = [
    Input("f-opus", "value"),
    Input("f-type", "value"),
    Input("f-sessions", "value"),
    Input("f-postes", "value"),
    Input("f-players", "value"),
    Input("theme-store", "data"),
]


@app.callback(
    Output("hq-hero", "children"),
    Output("hq-kpi-grid", "children"),
    Output("hq-streak-badges", "children"),
    Output("hq-form-ribbon", "children"),
    Output("hq-trend-chart", "figure"),
    Output("hq-opus-duel", "children"),
    Output("hq-opus-player-chart", "figure"),
    Output("hq-comp-duel", "children"),
    Output("hq-comp-chart", "figure"),
    *GLOBAL_FILTER_INPUTS,
)
def update_tab_hq(opus, types, sessions, postes, players, is_light):
    _, df = filter_dataframes(opus, types, sessions, postes, players)
    m = get_matches_df(df)
    k = compute_collective_kpis(m)

    hero = html.Div(
        [
            html.Div(render_club_logo(size=150, class_name="watermark-svg"), className="hero-watermark"),
            html.Div(
                [
                    render_club_logo(size=58, class_name="hero-logo"),
                    html.Div([html.H2(CLUB_NAME, className="hero-title"), html.P(CLUB_SUBTITLE, className="hero-sub")]),
                ],
                className="hero-left",
            ),
            html.Div(
                [
                    html.Div([html.Span("SESSIONS", className="chip-lbl"), html.Span(m["Session_ID"].nunique(), className="chip-val")], className="hero-stat-chip"),
                    html.Div([html.Span("PTS / MATCH", className="chip-lbl"), html.Span(f"{k['ppm']:.2f}", className="chip-val text-cyan")], className="hero-stat-chip"),
                    html.Div([html.Span("DIFF. BUTS", className="chip-lbl"), html.Span(f"{k['diff']:+d}", className=f"chip-val {'text-win' if k['diff'] >= 0 else 'text-loss'}")], className="hero-stat-chip"),
                ],
                className="hero-right",
            ),
        ],
        className="hq-hero-banner",
    )

    if m.empty:
        ef = empty_figure("Aucune donnée pour ces filtres", is_light)
        return hero, render_empty_state(), None, render_empty_state("Aucun match sur cette sélection"), ef, render_empty_state(), ef, render_empty_state(), ef

    w_pct = safe_div(k["v"], k["matchs"], 100.0)
    d_pct = safe_div(k["n"], k["matchs"], 100.0)
    l_pct = safe_div(k["d"], k["matchs"], 100.0)
    note_txt = "—" if pd.isna(k["note_moy"]) else f"{k['note_moy']:.2f}"

    kpi_grid = html.Div(
        [
            html.Div([
                html.Div([html.Span("MATCHS JOUÉS", className="kpi-label"), html.I(className="bi bi-controller text-cyan")], className="kpi-top"),
                html.Div(k["matchs"], className="kpi-value"),
                html.Div(f"Moy. {m['Squad_Size'].mean():.1f} joueurs / match", className="kpi-foot"),
            ], className="kpi-card"),
            html.Div([
                html.Div([html.Span("BILAN V / N / D", className="kpi-label"), html.I(className="bi bi-bar-chart-steps text-win")], className="kpi-top"),
                html.Div([
                    html.Span(k["v"], className="text-win"), html.Span(" / ", className="text-muted"),
                    html.Span(k["n"], className="text-draw"), html.Span(" / ", className="text-muted"),
                    html.Span(k["d"], className="text-loss"),
                ], className="kpi-value"),
                html.Div([
                    html.Div(className="vnd-seg vnd-w", style={"width": f"{w_pct:.1f}%"}),
                    html.Div(className="vnd-seg vnd-d", style={"width": f"{d_pct:.1f}%"}),
                    html.Div(className="vnd-seg vnd-l", style={"width": f"{l_pct:.1f}%"}),
                ], className="vnd-bar-wrap"),
            ], className="kpi-card"),
            html.Div([
                html.Div([html.Span("WINRATE", className="kpi-label"), html.I(className="bi bi-graph-up-arrow text-win")], className="kpi-top"),
                html.Div(f"{k['winrate']:.1f}%", className=f"kpi-value {'text-win' if k['winrate'] >= 50 else 'text-draw'}"),
                html.Div(f"{k['ppm']:.2f} pts par match", className="kpi-foot"),
            ], className="kpi-card"),
            html.Div([
                html.Div([html.Span("BUTS POUR / CONTRE", className="kpi-label"), html.I(className="bi bi-bullseye text-cyan")], className="kpi-top"),
                html.Div([html.Span(k["bp"], className="text-win"), html.Span(" : ", className="text-muted"), html.Span(k["bc"], className="text-loss")], className="kpi-value"),
                html.Div(f"{k['bpm']:.2f} marqués • {k['bcm']:.2f} encaissés", className="kpi-foot"),
            ], className="kpi-card"),
            html.Div([
                html.Div([html.Span("NOTE ÉQUIPE", className="kpi-label"), html.I(className="bi bi-star-fill text-draw")], className="kpi-top"),
                html.Div(note_txt, className="kpi-value", style={"color": rating_color(k["note_moy"])}),
                html.Div("Moy. collective", className="kpi-foot"),
            ], className="kpi-card"),
            html.Div([
                html.Div([html.Span("CS & RAGE-QUITS", className="kpi-label"), html.I(className="bi bi-shield-check text-win")], className="kpi-top"),
                html.Div([html.Span(k["cs"], className="text-win"), html.Span(" / ", className="text-muted"), html.Span(k["rq"], className="text-draw")], className="kpi-value"),
                html.Div(f"{k['cs_pct']:.0f}% CS • {k['rq']} DNF provoqués", className="kpi-foot"),
            ], className="kpi-card"),
        ],
        className="kpi-grid-6",
    )

    st = k["streaks"]
    streaks_ui = html.Div([
        html.Span(f"Série en cours : {st['current']}", className="meta-pill"),
        html.Span(f"Record V : {st['max_win']}", className="meta-pill meta-pill-win"),
        html.Span(f"Invincibilité : {st['max_unbeaten']}", className="meta-pill meta-pill-cyan"),
    ], className="streak-pills-wrap")

    badges = []
    for _, row in m.tail(20).iterrows():
        code = {"Victoire": "V", "Nul": "N", "Défaite": "D"}.get(row["Resultat_Reel"], "?")
        cls  = {"Victoire": "form-dot form-w", "Nul": "form-dot form-d", "Défaite": "form-dot form-l"}.get(row["Resultat_Reel"], "form-dot")
        rq_s = " (Rage-Quit)" if row["Is_RageQuit"] else ""
        nt_s = "—" if pd.isna(row["Match_Team_Note"]) else f"{row['Match_Team_Note']:.2f}"
        tip = f"{row['Opus']} | {row['Adversaire']} ({row['Type']})\nScore : {row['Score']}{rq_s}\n{fmt_fr_date(row['Date'], True)} • Note : {nt_s}"
        badges.append(html.Div([
            html.Span(code, className="form-dot-letter"),
            html.Span(row["Score"], className="form-dot-score"),
        ], className=cls, title=tip))
    form_ribbon = html.Div(badges, className="form-ribbon")

    sess = (
        m.groupby(["Session_Num", "Session_ID", "Opus"], as_index=False)
        .agg(Matchs=("ID_Match", "count"), Wins=("Resultat_Reel", lambda s: (s == "Victoire").sum()), Note_Moy=("Match_Team_Note", "mean"))
        .sort_values("Session_Num")
    )
    sess["Cum_WR"] = (sess["Wins"].cumsum() / sess["Matchs"].cumsum() * 100).round(1)
    sess["Short"] = sess["Session_ID"] + " (" + sess["Opus"] + ")"

    fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
    fig_trend.add_trace(
        go.Scatter(
            x=sess["Short"], y=sess["Note_Moy"].round(2), name="Note Moyenne",
            mode="lines+markers", line=dict(color="#38BDF8", width=3, shape="spline"),
            marker=dict(size=7), fill="tozeroy", fillcolor="rgba(56,189,248,0.10)",
        ),
        secondary_y=False,
    )
    fig_trend.add_trace(
        go.Scatter(
            x=sess["Short"], y=sess["Cum_WR"], name="Winrate Cumulé (%)",
            mode="lines+markers", line=dict(color="#10B981", width=2.5, dash="dash", shape="spline"),
            marker=dict(size=6),
        ),
        secondary_y=True,
    )
    style_plotly(fig_trend, is_light, height=300)
    fig_trend.update_layout(hovermode="x unified", margin=dict(l=48, r=52, t=42, b=36))
    fig_trend.update_yaxes(title_text="Note", range=[5, 10], secondary_y=False)
    fig_trend.update_yaxes(title_text="Winrate %", range=[0, 100], showgrid=False, secondary_y=True)

    opus_cards = []
    for op in sorted(m["Opus"].unique()):
        ko = compute_collective_kpis(m[m["Opus"] == op])
        acc = "#38BDF8" if op == "FC27" else "#A78BFA"
        opus_cards.append(html.Div([
            html.Div([html.Span(op, className="duel-title", style={"color": acc}), html.Span(f"{ko['matchs']} matchs", className="duel-sub")], className="duel-box-head"),
            html.Div([
                html.Div([html.Span("Winrate", className="dm-l"), html.Span(f"{ko['winrate']:.1f}%", className="dm-v text-win")]),
                html.Div([html.Span("Buts/M", className="dm-l"), html.Span(f"{ko['bpm']:.2f}", className="dm-v")]),
                html.Div([html.Span("Enc./M", className="dm-l"), html.Span(f"{ko['bcm']:.2f}", className="dm-v")]),
                html.Div([html.Span("Note", className="dm-l"), html.Span("—" if pd.isna(ko["note_moy"]) else f"{ko['note_moy']:.2f}", className="dm-v text-cyan")]),
                html.Div([html.Span("Rage-Q", className="dm-l"), html.Span(ko["rq"], className="dm-v text-draw")]),
            ], className="duel-metrics"),
        ], className="duel-box", style={"borderTop": f"2px solid {acc}"}))
    opus_duel_ui = html.Div(opus_cards, className="duel-grid")

    p_opus = df.groupby(["Joueur", "Opus"], as_index=False)["Note"].mean().pivot(index="Joueur", columns="Opus", values="Note").reset_index()
    fig_opus = go.Figure()
    if "FC26" in p_opus.columns:
        fig_opus.add_trace(go.Bar(x=p_opus["Joueur"], y=p_opus["FC26"].round(2), name="FC26", marker_color="#A78BFA"))
    if "FC27" in p_opus.columns:
        fig_opus.add_trace(go.Bar(x=p_opus["Joueur"], y=p_opus["FC27"].round(2), name="FC27", marker_color="#38BDF8"))
    style_plotly(fig_opus, is_light, height=250)
    fig_opus.update_layout(barmode="group", margin=dict(l=38, r=16, t=38, b=30))
    fig_opus.update_yaxes(range=[5, 10])

    comp_cards = []
    for tp in sorted(m["Type"].unique()):
        kt = compute_collective_kpis(m[m["Type"] == tp])
        col = "#F59E0B" if tp == "Playoff" else "#10B981"
        comp_cards.append(html.Div([
            html.Div([html.Span(tp, className="duel-title", style={"color": col}), html.Span(f"{kt['matchs']} matchs", className="duel-sub")], className="duel-box-head"),
            html.Div([
                html.Div([html.Span("Winrate", className="dm-l"), html.Span(f"{kt['winrate']:.1f}%", className="dm-v")]),
                html.Div([html.Span("Pts/M", className="dm-l"), html.Span(f"{kt['ppm']:.2f}", className="dm-v")]),
                html.Div([html.Span("Note", className="dm-l"), html.Span("—" if pd.isna(kt["note_moy"]) else f"{kt['note_moy']:.2f}", className="dm-v")]),
            ], className="duel-metrics"),
        ], className="duel-box", style={"borderTop": f"2px solid {col}"}))
    comp_duel_ui = html.Div(comp_cards, className="duel-grid")

    comp_df = m.groupby("Type", as_index=False).agg(
        Winrate=("Resultat_Reel", lambda s: round(safe_div((s == "Victoire").sum(), len(s), 100.0), 1)),
        CleanSheet=("Clean_Sheet", lambda s: round(safe_div(s.sum(), len(s), 100.0), 1)),
    )
    fig_comp = go.Figure([
        go.Bar(x=comp_df["Type"], y=comp_df["Winrate"], name="Winrate %", marker_color="#10B981"),
        go.Bar(x=comp_df["Type"], y=comp_df["CleanSheet"], name="Clean Sheet %", marker_color="#38BDF8"),
    ])
    style_plotly(fig_comp, is_light, height=250)
    fig_comp.update_layout(barmode="group", margin=dict(l=40, r=16, t=38, b=30))
    fig_comp.update_yaxes(range=[0, 100])

    return hero, kpi_grid, streaks_ui, form_ribbon, fig_trend, opus_duel_ui, fig_opus, comp_duel_ui, fig_comp


# ==============================================================================
# 9. CALLBACK ONGLET 2 : SCOUTING JOUEUR
# ==============================================================================

@app.callback(
    Output("player-hero-card", "children"),
    Output("player-radar-chart", "figure"),
    Output("player-impact-kpis", "children"),
    Output("player-evolution-chart", "figure"),
    Output("player-records-positions", "children"),
    Input("sel-player-profile", "value"),
    *GLOBAL_FILTER_INPUTS,
)
def update_tab_player(player, opus, types, sessions, postes, players, is_light):
    ctx_df, df = filter_dataframes(opus, types, sessions, postes, players)
    st_all = compute_player_summary(df, get_matches_df(ctx_df))
    if st_all.empty or player not in st_all["Joueur"].values:
        ef = empty_figure("Joueur absent des filtres actuels", is_light)
        return render_empty_state("Joueur absent des filtres actuels"), ef, render_empty_state(), ef, render_empty_state()

    st = st_all[st_all["Joueur"] == player].iloc[0]
    p_df = df[df["Joueur"] == player]
    col = get_player_color(player)
    postes_str = " • ".join(sorted(p_df["Poste"].unique()))

    hero = html.Div(
        [
            html.Div([
                render_player_avatar(player, size=76, border_color=col),
                html.Div([
                    html.Div([html.H3(player, className="scouting-name"), html.Span(st["Poste_Maj"], className="role-chip")], className="scouting-name-row"),
                    html.Div(f"Postes joués : {postes_str}", className="scouting-sub"),
                    html.Div([
                        html.Span(f"{int(st['Matchs'])} matchs", className="meta-pill"),
                        html.Span(f"{st['Winrate']:.1f}% Winrate", className="meta-pill meta-pill-win"),
                        html.Span(f"{int(st['MOM'])} MOM ({st['MOM_Pct']:.1f}%)", className="meta-pill meta-pill-draw"),
                    ], className="scouting-tags mt-2"),
                ]),
            ], className="scouting-hero-left"),
            html.Div(
                html.Div([
                    html.Span("NOTE MOYENNE", className="big-rating-lbl"),
                    html.Div("—" if pd.isna(st["Note_Moy"]) else f"{st['Note_Moy']:.2f}", className="big-rating-val", style={"color": rating_color(st["Note_Moy"])}),
                    html.Span(f"Régularité (σ) : {st['Note_SD']:.2f}", className="big-rating-sd"),
                ], className="big-rating-box"),
            ),
        ],
        className="scouting-hero mt-3",
        style={"borderLeft": f"4px solid {col}"},
    )

    rad = compute_radar_scores(st_all)
    r_row = rad[rad["Joueur"] == player].iloc[0]
    axes = ["Attaque", "Création", "Passing", "Défense", "Impact / Note", "Discipline"]
    vals = [r_row["R_Attaque"], r_row["R_Creation"], r_row["R_Passing"], r_row["R_Defense"], r_row["R_Impact"], r_row["R_Discipline"]]
    fig_rad = go.Figure(go.Scatterpolar(
        r=vals + [vals[0]], theta=axes + [axes[0]], fill="toself",
        name=player, line=dict(color=col, width=2.5), fillcolor=hex_to_rgba(col, 0.22),
    ))
    style_plotly(fig_rad, is_light, height=330)
    grid_c = "rgba(15,23,42,0.12)" if is_light else "rgba(255,255,255,0.10)"
    fig_rad.update_layout(
        showlegend=False, margin=dict(l=46, r=46, t=26, b=26),
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, range=[0, 100], showticklabels=False, gridcolor=grid_c, linecolor=grid_c),
            angularaxis=dict(gridcolor=grid_c, linecolor=grid_c, tickfont=dict(color="#1E293B" if is_light else "#CBD5E1", size=12)),
        ),
    )

    delta = st["Impact_Delta"]
    delta_txt = "N/A (tous les matchs)" if pd.isna(delta) else f"{delta:+.1f} pts"
    delta_cls = "text-muted" if pd.isna(delta) else ("text-win" if delta >= 0 else "text-loss")
    impact_ui = html.Div([
        html.Div([
            html.Div([
                html.Span("WINRATE AVEC LUI", className="impact-lbl"),
                html.Span("—" if pd.isna(st["WR_Avec"]) else f"{st['WR_Avec']:.1f}%", className="impact-val text-win"),
                html.Span(f"{int(st['Matchs'])} matchs", className="impact-sub"),
            ], className="impact-col"),
            html.Div([
                html.Span("IMPACT NET", className="impact-lbl"),
                html.Span(delta_txt, className=f"impact-delta-val {delta_cls}"),
            ], className="impact-delta-box"),
            html.Div([
                html.Span("WINRATE SANS LUI", className="impact-lbl"),
                html.Span("—" if pd.isna(st["WR_Sans"]) else f"{st['WR_Sans']:.1f}%", className="impact-val"),
                html.Span(f"{int(st['Matchs_Sans'])} matchs", className="impact-sub"),
            ], className="impact-col"),
        ], className="impact-banner"),
        html.Div([
            html.Div([html.Span("BUTS (PAR MATCH)", className="mk-l"), html.Span(f"{int(st['Buts'])} ({st['Buts_PM']:.2f})", className="mk-v text-win")], className="mini-kpi"),
            html.Div([html.Span("PASSES D. (PAR MATCH)", className="mk-l"), html.Span(f"{int(st['Passes_D'])} ({st['PD_PM']:.2f})", className="mk-v text-cyan")], className="mini-kpi"),
            html.Div([html.Span("CONTRIBUTIONS G+A", className="mk-l"), html.Span(f"{int(st['GA'])} ({st['GA_PM']:.2f}/m)", className="mk-v")], className="mini-kpi"),
            html.Div([html.Span("IMPLICATION BUTS ÉQ.", className="mk-l"), html.Span(f"{st['Implication']:.1f}%", className="mk-v text-draw")], className="mini-kpi"),
            html.Div([html.Span("TIRS & EFFICACITÉ", className="mk-l"), html.Span(f"{int(st['Tirs'])} • {st['Efficacite']:.1f}%", className="mk-v")], className="mini-kpi"),
            html.Div([html.Span("% PASSES RÉUSSIES", className="mk-l"), html.Span("—" if pd.isna(st["Pct_Passes"]) else f"{st['Pct_Passes']:.1f}%", className="mk-v")], className="mini-kpi"),
            html.Div([html.Span("% TACLES RÉUSSIS", className="mk-l"), html.Span("—" if pd.isna(st["Pct_Tacles"]) else f"{st['Pct_Tacles']:.1f}%", className="mk-v")], className="mini-kpi"),
            html.Div([
                html.Span("ARRÊTS / CARTONS R.", className="mk-l"),
                html.Span([
                    html.Span(int(st["Arrets"]), className="text-cyan"), " / ",
                    html.Span(int(st["Rouges"]), className="text-loss" if st["Rouges"] > 0 else "text-muted"),
                ], className="mk-v"),
            ], className="mini-kpi"),
        ], className="mini-kpi-grid mt-3"),
    ])

    evol = (
        p_df.groupby(["Session_Num", "Session_ID", "Opus"], as_index=False)
        .agg(Note=("Note", "mean"), GA=("GA", "sum"))
        .sort_values("Session_Num")
    )
    evol["Label"] = evol["Session_ID"] + " (" + evol["Opus"] + ")"
    fig_evol = make_subplots(specs=[[{"secondary_y": True}]])
    fig_evol.add_trace(go.Bar(x=evol["Label"], y=evol["GA"], name="G+A Session", marker_color="rgba(16,185,129,0.35)"), secondary_y=True)
    fig_evol.add_trace(go.Scatter(x=evol["Label"], y=evol["Note"].round(2), name="Note Moy.", mode="lines+markers", line=dict(color=col, width=3, shape="spline"), marker=dict(size=7)), secondary_y=False)
    style_plotly(fig_evol, is_light, height=290)
    fig_evol.update_layout(hovermode="x unified", margin=dict(l=44, r=44, t=38, b=32))
    fig_evol.update_yaxes(title_text="Note", range=[5, 10], secondary_y=False)
    fig_evol.update_yaxes(title_text="G+A", showgrid=False, secondary_y=True)

    max_note = p_df["Note"].max()
    pos_vc = p_df["Poste"].value_counts()
    total_p = int(pos_vc.sum())
    est_src = [s for s in p_df["Source_Poste"].dropna().unique() if re.search(r"estim|50/50|approx|inconnu", str(s), re.I)]

    rec_children = [
        html.Div([
            html.Div([html.Span("Meilleure Note"), html.Span("—" if pd.isna(max_note) else f"{max_note:.1f} / 10", className="text-cyan fw-bold")], className="record-row"),
            html.Div([html.Span("Record Buts (1 match)"), html.Span(int(p_df["Buts"].max()), className="text-win fw-bold")], className="record-row"),
            html.Div([html.Span("Record Passes D. (1 match)"), html.Span(int(p_df["Passes_D"].max()), className="text-draw fw-bold")], className="record-row"),
            html.Div([html.Span("Record Arrêts (1 match)"), html.Span(int(p_df["Arrets"].max()), className="fw-bold")], className="record-row"),
        ], className="record-list"),
        html.Hr(className="fc-divider"),
        html.Div("Répartition des Postes", className="sub-section-title mb-2"),
    ]
    for poste_name, cnt in pos_vc.items():
        pct = safe_div(cnt, total_p, 100.0)
        rec_children.append(html.Div([
            html.Div([html.Span(poste_name), html.Span(f"{cnt} matchs ({pct:.0f}%)", className="text-muted")], className="pos-bar-meta"),
            html.Div(html.Div(className="bar-cell-fill", style={"width": f"{pct:.1f}%", "background": "#38BDF8"}), className="bar-cell-track"),
        ], className="pos-bar-row"))
    if est_src:
        rec_children.append(html.Div([
            html.I(className="bi bi-info-circle"),
            html.Span("Note fiabilité poste : " + " ; ".join(est_src)),
        ], className="source-note mt-2"))

    return hero, fig_rad, impact_ui, fig_evol, html.Div(rec_children)


# ==============================================================================
# 10. CALLBACK ONGLET 3 : COMPARATEUR, LEADERBOARDS & SYNERGIES
# ==============================================================================

@app.callback(
    Output("comp-cards-row", "children"),
    Output("comp-radar-chart", "figure"),
    Output("comp-stat-table", "children"),
    Output("leaderboard-table", "children"),
    Output("lb-min-label", "children"),
    Output("synergy-heatmap", "figure"),
    Output("squad-size-chart", "figure"),
    Input("comp-players", "value"),
    Input("lb-min-matches", "value"),
    Input("lb-sort-col", "value"),
    *GLOBAL_FILTER_INPUTS,
)
def update_tab_compare(sel_comp, min_m, sort_col, opus, types, sessions, postes, players, is_light):
    ctx_df, df = filter_dataframes(opus, types, sessions, postes, players)
    ctx_m = get_matches_df(ctx_df)
    st_all = compute_player_summary(df, ctx_m)
    min_m = min_m or 1
    lb_lbl = f"MIN. MATCHS : {min_m}"

    sel_list = (sel_comp or [])[:4]
    st_comp = st_all[st_all["Joueur"].isin(sel_list)] if not st_all.empty else pd.DataFrame()

    if len(st_comp) < 2:
        comp_cards = render_empty_state("Sélectionne entre 2 et 4 joueurs", "Utilise le sélecteur en haut à droite de cette carte.")
        fig_comp_rad = empty_figure("Sélectionne au moins 2 joueurs présents dans les filtres.", is_light)
        comp_tbl = None
    else:
        comp_cards = html.Div([
            html.Div([
                render_player_avatar(r["Joueur"], size=48, border_color=get_player_color(r["Joueur"])),
                html.Div([
                    html.Div(r["Joueur"], className="comp-mini-name"),
                    html.Div(f"{r['Poste_Maj']} • {int(r['Matchs'])} matchs", className="comp-mini-sub"),
                ]),
                render_rating_pill(r["Note_Moy"]),
            ], className="comp-mini-card", style={"borderTop": f"3px solid {get_player_color(r['Joueur'])}"})
            for _, r in st_comp.iterrows()
        ], className="comp-cards-grid")

        rad_all = compute_radar_scores(st_all)
        rad_sel = rad_all[rad_all["Joueur"].isin(sel_list)]
        axes = ["Attaque", "Création", "Passing", "Défense", "Impact / Note", "Discipline"]
        fig_comp_rad = go.Figure()
        for _, r in rad_sel.iterrows():
            c = get_player_color(r["Joueur"])
            vals = [r["R_Attaque"], r["R_Creation"], r["R_Passing"], r["R_Defense"], r["R_Impact"], r["R_Discipline"]]
            fig_comp_rad.add_trace(go.Scatterpolar(
                r=vals + [vals[0]], theta=axes + [axes[0]], fill="toself",
                name=r["Joueur"], line=dict(color=c, width=2.5), fillcolor=hex_to_rgba(c, 0.14),
            ))
        style_plotly(fig_comp_rad, is_light, height=340)
        grid_c = "rgba(15,23,42,0.12)" if is_light else "rgba(255,255,255,0.10)"
        fig_comp_rad.update_layout(
            margin=dict(l=42, r=42, t=42, b=24),
            polar=dict(
                bgcolor="rgba(0,0,0,0)",
                radialaxis=dict(visible=True, range=[0, 100], showticklabels=False, gridcolor=grid_c, linecolor=grid_c),
                angularaxis=dict(gridcolor=grid_c, linecolor=grid_c, tickfont=dict(color="#1E293B" if is_light else "#CBD5E1", size=11)),
            ),
        )

        metrics = [
            ("Note Moyenne",      "Note_Moy",     "{:.2f}",  True),
            ("Winrate (%)",       "Winrate",      "{:.1f}%", True),
            ("Buts / Match",      "Buts_PM",      "{:.2f}",  True),
            ("Passes D / Match",  "PD_PM",        "{:.2f}",  True),
            ("G+A / Match",       "GA_PM",        "{:.2f}",  True),
            ("Implication (%)",   "Implication",  "{:.1f}%", True),
            ("Efficacité Tirs",   "Efficacite",   "{:.1f}%", True),
            ("% Passes Réussies", "Pct_Passes",   "{:.1f}%", True),
            ("% Tacles Réussis",  "Pct_Tacles",   "{:.1f}%", True),
            ("Taux MOM (%)",      "MOM_Pct",      "{:.1f}%", True),
            ("Impact AVEC/SANS",  "Impact_Delta", "{:+.1f}", True),
            ("Cartons Rouges",    "Rouges",       "{:.0f}",  False),
        ]
        head = html.Thead(html.Tr(
            [html.Th("STATISTIQUE")] +
            [html.Th(p, style={"color": get_player_color(p)}) for p in st_comp["Joueur"]]
        ))
        body_rows = []
        for lbl, col_k, fmt, higher in metrics:
            vals = st_comp[col_k].tolist()
            valid = [v for v in vals if pd.notna(v)]
            best = (max(valid) if higher else min(valid)) if valid else np.nan
            tds = [html.Td(lbl, className="comp-metric-lbl")]
            for v in vals:
                is_win = pd.notna(v) and pd.notna(best) and v == best and len(set(valid)) > 1
                txt = "—" if pd.isna(v) else fmt.format(v)
                tds.append(html.Td(txt, className="comp-cell-winner" if is_win else "comp-cell"))
            body_rows.append(html.Tr(tds))
        comp_tbl = html.Div(html.Table([head, html.Tbody(body_rows)], className="fc-comp-table"), className="table-responsive")

    # Leaderboard
    if st_all.empty or st_all[st_all["Matchs"] >= min_m].empty:
        lb_ui = render_empty_state("Aucun joueur n'atteint ce seuil de matchs.")
    else:
        lb_df = st_all[st_all["Matchs"] >= min_m].sort_values(sort_col or "Note_Moy", ascending=False, na_position="last")
        lb_rows = []
        for _, r in lb_df.iterrows():
            delta = r["Impact_Delta"]
            delta_cell = html.Span("—", className="text-muted") if pd.isna(delta) else html.Span(f"{delta:+.1f} pts", className="text-win fw-semibold" if delta >= 0 else "text-loss fw-semibold")
            lb_rows.append(html.Tr([
                html.Td(html.Div([render_player_avatar(r["Joueur"], 30), html.Span(r["Joueur"], className="fw-semibold")], className="tbl-player-cell")),
                html.Td(int(r["Matchs"]), className="text-center"),
                html.Td(render_bar_cell(r["Winrate"], 100, "#10B981")),
                html.Td(render_rating_pill(r["Note_Moy"]), className="text-center"),
                html.Td(int(r["Buts"]), className="text-center"),
                html.Td(int(r["Passes_D"]), className="text-center"),
                html.Td(int(r["GA"]), className="text-center fw-bold text-cyan"),
                html.Td(render_bar_cell(r["Implication"], 100, "#F59E0B")),
                html.Td("—" if pd.isna(r["Efficacite"]) else f"{r['Efficacite']:.1f}%", className="text-end"),
                html.Td("—" if pd.isna(r["Pct_Passes"]) else f"{r['Pct_Passes']:.1f}%", className="text-end"),
                html.Td(f"{r['MOM_Pct']:.1f}%", className="text-end"),
                html.Td(delta_cell, className="text-end"),
            ]))
        lb_ui = build_styled_table(
            [
                ("Joueur", ""), ("MJ", "text-center"), ("Winrate", ""), ("Note", "text-center"),
                ("Buts", "text-center"), ("PD", "text-center"), ("G+A", "text-center"),
                ("Implic. %", ""), ("Finition", "text-end"), ("Passes %", "text-end"),
                ("MOM %", "text-end"), ("Avec/Sans", "text-end"),
            ],
            lb_rows,
        )

   # Heatmap Synergies (échelle dynamique [min, max] avec pivot à 50 %)
    duos = compute_duos(df)
    if duos.empty:
        fig_heat = empty_figure("Pas assez de matchs communs pour calculer les duos.", is_light)
    else:
        p_order = sorted(df["Joueur"].unique().tolist())
        z_mat = duos.pivot(index="P2", columns="P1", values="Winrate").reindex(index=p_order, columns=p_order)
        txt_mat = z_mat.apply(lambda col: col.map(lambda v: "" if pd.isna(v) else f"{v:.1f}%"))
        tip_piv = duos.assign(
            Tip=lambda d: "<b>" + d["P1"] + " × " + d["P2"] + "</b><br>Winrate : <b>" + d["Winrate"].astype(str)
            + "%</b><br>Matchs ensemble : " + d["Matchs"].astype(str)
            + "<br>Buts/match : " + d["BPM"].astype(str) + " • Note duo : " + d["Note_Duo"].astype(str)
        ).pivot(index="P2", columns="P1", values="Tip").reindex(index=p_order, columns=p_order).fillna("")

        zmin = float(duos["Winrate"].min())
        zmax = float(duos["Winrate"].max())
        if zmax - zmin < 1.0:
            zmin = max(0.0, zmin - 5.0)
            zmax = min(100.0, zmax + 5.0)

        # Place le pivot ambre exactement sur 50 % s'il est dans l'intervalle
        if zmin < 50.0 < zmax:
            mid_pos = max(0.15, min(0.85, (50.0 - zmin) / (zmax - zmin)))
        else:
            mid_pos = 0.5

        fig_heat = go.Figure(go.Heatmap(
            z=z_mat.values, x=p_order, y=p_order,
            text=txt_mat.values, texttemplate="%{text}",
            textfont=dict(color="#0B0F19", size=11, family="Space Grotesk, sans-serif"),
            customdata=tip_piv.values,
            hovertemplate="%{customdata}<extra></extra>",
            colorscale=[[0.0, "#EF4444"], [mid_pos, "#F59E0B"], [1.0, "#10B981"]],
            zmin=zmin, zmax=zmax, xgap=3, ygap=3,
            colorbar=dict(
                orientation="h", y=-0.25, len=0.7, thickness=12,
                ticksuffix="%",
                tickfont=dict(color="#475569" if is_light else "#94A3B8"),
            ),
        ))
        style_plotly(fig_heat, is_light, height=370)
        fig_heat.update_layout(margin=dict(l=80, r=20, t=14, b=65))
        fig_heat.update_yaxes(showgrid=False, autorange="reversed")
        
    # Taille de l'escouade
    if ctx_m.empty:
        fig_sq = empty_figure("Aucun match disponible.", is_light)
    else:
        sq = (
            ctx_m.groupby("Squad_Size", as_index=False)
            .agg(
                Matchs=("ID_Match", "count"),
                Winrate=("Resultat_Reel", lambda s: round(safe_div((s == "Victoire").sum(), len(s), 100.0), 1)),
                BPM=("Buts_Pour", lambda s: round(safe_div(s.sum(), len(s)), 2)),
            )
            .sort_values("Squad_Size")
        )
        sq["Lbl"] = sq["Squad_Size"].astype(str) + " joueurs (" + sq["Matchs"].astype(str) + "m)"
        fig_sq = make_subplots(specs=[[{"secondary_y": True}]])
        fig_sq.add_trace(go.Bar(x=sq["Lbl"], y=sq["Winrate"], name="Winrate %", marker_color="#38BDF8"), secondary_y=False)
        fig_sq.add_trace(go.Scatter(x=sq["Lbl"], y=sq["BPM"], name="Buts / Match", mode="lines+markers", line=dict(color="#F59E0B", width=3, shape="spline"), marker=dict(size=8)), secondary_y=True)
        style_plotly(fig_sq, is_light, height=370)
        fig_sq.update_layout(hovermode="x unified", margin=dict(l=48, r=48, t=46, b=42))
        fig_sq.update_yaxes(title_text="Winrate %", range=[0, 100], secondary_y=False)
        fig_sq.update_yaxes(title_text="Buts/M", showgrid=False, secondary_y=True)

    return comp_cards, fig_comp_rad, comp_tbl, lb_ui, lb_lbl, fig_heat, fig_sq


# ==============================================================================
# 11. CALLBACK ONGLET 4 : ANALYSE PAR POSTE
# ==============================================================================

@app.callback(
    Output("roles-overview-cards", "children"),
    Output("role-ranking-table", "children"),
    Output("role-polyvalence-chart", "figure"),
    Input("sel-role-rank", "value"),
    *GLOBAL_FILTER_INPUTS,
)
def update_tab_roles(sel_role, opus, types, sessions, postes, players, is_light):
    _, df = filter_dataframes(opus, types, sessions, postes, players)
    if df.empty:
        return render_empty_state(), render_empty_state(), empty_figure("Aucune donnée.", is_light)

    cards = []
    for role, grp in df.groupby("Poste"):
        acc = ROLE_COLORS.get(role, "#A78BFA")
        n = len(grp)
        note = grp["Note"].mean()
        buts_pm = safe_div(grp["Buts"].sum(), n)
        pd_pm = safe_div(grp["Passes_D"].sum(), n)
        eff = safe_div(grp["Buts"].sum(), grp["Tirs"].sum(), 100.0)
        p_pct = grp["Pct_Passes"].mean()
        t_pct = grp["Pct_Tacles"].mean()
        arr_pm = safe_div(grp["Arrets"].sum(), n)
        bc_pm = safe_div(grp["Buts_Contre"].sum(), n)
        mom_pct = safe_div(grp["MOM"].sum(), n, 100.0)

        if role == "Buteur":
            specs = [
                html.Div([html.Span("Buts/M", className="dm-l"), html.Span(f"{buts_pm:.2f}", className="dm-v text-win")]),
                html.Div([html.Span("Finition", className="dm-l"), html.Span(f"{eff:.1f}%", className="dm-v")]),
                html.Div([html.Span("MOM %", className="dm-l"), html.Span(f"{mom_pct:.1f}%", className="dm-v text-draw")]),
            ]
        elif role == "Gardien":
            specs = [
                html.Div([html.Span("Arrêts/M", className="dm-l"), html.Span(f"{arr_pm:.2f}", className="dm-v text-cyan")]),
                html.Div([html.Span("Enc./M", className="dm-l"), html.Span(f"{bc_pm:.2f}", className="dm-v text-loss")]),
                html.Div([html.Span("MOM %", className="dm-l"), html.Span(f"{mom_pct:.1f}%", className="dm-v text-draw")]),
            ]
        else:
            specs = [
                html.Div([html.Span("G+A/M", className="dm-l"), html.Span(f"{buts_pm + pd_pm:.2f}", className="dm-v text-cyan")]),
                html.Div([html.Span("Passes %", className="dm-l"), html.Span("—" if pd.isna(p_pct) else f"{p_pct:.1f}%", className="dm-v")]),
                html.Div([html.Span("Tacles %", className="dm-l"), html.Span("—" if pd.isna(t_pct) else f"{t_pct:.1f}%", className="dm-v")]),
            ]

        cards.append(html.Div([
            html.Div([
                html.Div([html.H5(role, className="fc-card-title", style={"color": acc}), html.Span(f"{n} apparitions", className="fc-card-sub")]),
                render_rating_pill(note),
            ], className="d-flex justify-content-between align-items-center mb-3"),
            html.Div(specs, className="duel-metrics"),
        ], className="fc-card", style={"borderTop": f"3px solid {acc}"}))
    overview = html.Div(cards, className="roles-grid")

    rdf = df[df["Poste"] == sel_role]
    if rdf.empty:
        rank_ui = render_empty_state("Aucun joueur à ce poste sur les filtres actuels.")
    else:
        rk_rows = []
        for p, g in rdf.groupby("Joueur"):
            n = len(g)
            rk_rows.append({
                "Joueur": p, "MJ": g["ID_Match"].nunique(), "Note": g["Note"].mean(),
                "Winrate": safe_div((g["Resultat_Reel"] == "Victoire").sum(), n, 100.0),
                "Buts_PM": safe_div(g["Buts"].sum(), n), "PD_PM": safe_div(g["Passes_D"].sum(), n),
                "Finition": safe_div(g["Buts"].sum(), g["Tirs"].sum(), 100.0),
                "Passes": g["Pct_Passes"].mean(), "Arrets_M": safe_div(g["Arrets"].sum(), n),
                "MOM_Pct": safe_div(g["MOM"].sum(), n, 100.0),
            })
        rk_df = pd.DataFrame(rk_rows).sort_values("Note", ascending=False)

        if sel_role == "Gardien":
            headers = [("Joueur", ""), ("MJ", "text-center"), ("Note", "text-center"), ("Winrate", ""), ("Arrêts/M", "text-end"), ("Passes %", "text-end"), ("MOM %", "text-end")]
            rows_html = [html.Tr([
                html.Td(html.Div([render_player_avatar(r["Joueur"], 28), html.Span(r["Joueur"])], className="tbl-player-cell")),
                html.Td(int(r["MJ"]), className="text-center"),
                html.Td(render_rating_pill(r["Note"]), className="text-center"),
                html.Td(render_bar_cell(r["Winrate"], 100, "#10B981")),
                html.Td(f"{r['Arrets_M']:.2f}", className="text-end"),
                html.Td("—" if pd.isna(r["Passes"]) else f"{r['Passes']:.1f}%", className="text-end"),
                html.Td(f"{r['MOM_Pct']:.1f}%", className="text-end"),
            ]) for _, r in rk_df.iterrows()]
        elif sel_role == "Buteur":
            headers = [("Joueur", ""), ("MJ", "text-center"), ("Note", "text-center"), ("Winrate", ""), ("Buts/M", "text-end"), ("PD/M", "text-end"), ("Finition", "text-end"), ("MOM %", "text-end")]
            rows_html = [html.Tr([
                html.Td(html.Div([render_player_avatar(r["Joueur"], 28), html.Span(r["Joueur"])], className="tbl-player-cell")),
                html.Td(int(r["MJ"]), className="text-center"),
                html.Td(render_rating_pill(r["Note"]), className="text-center"),
                html.Td(render_bar_cell(r["Winrate"], 100, "#10B981")),
                html.Td(f"{r['Buts_PM']:.2f}", className="text-end"),
                html.Td(f"{r['PD_PM']:.2f}", className="text-end"),
                html.Td(f"{r['Finition']:.1f}%", className="text-end"),
                html.Td(f"{r['MOM_Pct']:.1f}%", className="text-end"),
            ]) for _, r in rk_df.iterrows()]
        else:
            headers = [("Joueur", ""), ("MJ", "text-center"), ("Note", "text-center"), ("Winrate", ""), ("Buts/M", "text-end"), ("PD/M", "text-end"), ("Passes %", "text-end"), ("MOM %", "text-end")]
            rows_html = [html.Tr([
                html.Td(html.Div([render_player_avatar(r["Joueur"], 28), html.Span(r["Joueur"])], className="tbl-player-cell")),
                html.Td(int(r["MJ"]), className="text-center"),
                html.Td(render_rating_pill(r["Note"]), className="text-center"),
                html.Td(render_bar_cell(r["Winrate"], 100, "#10B981")),
                html.Td(f"{r['Buts_PM']:.2f}", className="text-end"),
                html.Td(f"{r['PD_PM']:.2f}", className="text-end"),
                html.Td("—" if pd.isna(r["Passes"]) else f"{r['Passes']:.1f}%", className="text-end"),
                html.Td(f"{r['MOM_Pct']:.1f}%", className="text-end"),
            ]) for _, r in rk_df.iterrows()]
        rank_ui = build_styled_table(headers, rows_html)

    poly = pd.crosstab(df["Joueur"], df["Poste"]).reset_index()
    fig_poly = go.Figure()
    for rc in [c for c in poly.columns if c != "Joueur"]:
        fig_poly.add_trace(go.Bar(
            y=poly["Joueur"], x=poly[rc], name=rc, orientation="h",
            marker_color=ROLE_COLORS.get(rc, "#94A3B8"),
        ))
    style_plotly(fig_poly, is_light, height=340)
    fig_poly.update_layout(barmode="stack", margin=dict(l=84, r=20, t=42, b=28))
    fig_poly.update_xaxes(showgrid=True, gridcolor="rgba(15,23,42,0.08)" if is_light else "rgba(255,255,255,0.06)")
    fig_poly.update_yaxes(showgrid=False)

    return overview, rank_ui, fig_poly


# ==============================================================================
# 12. CALLBACKS ONGLET 5 : SESSIONS & HISTORIQUE
# ==============================================================================

@app.callback(
    Output("sel-session-detail", "options"),
    Output("sel-session-detail", "value"),
    Input("f-opus", "value"),
    Input("f-type", "value"),
    Input("f-sessions", "value"),
    Input("f-postes", "value"),
    Input("f-players", "value"),
    State("sel-session-detail", "value"),
)
def sync_session_selector(opus, types, sessions, postes, players, current_val):
    _, df = filter_dataframes(opus, types, sessions, postes, players)
    if df.empty:
        return [], None
    avail = (
        df[["Session_Num", "Session_Label"]]
        .drop_duplicates()
        .sort_values("Session_Num", ascending=False)["Session_Label"]
        .tolist()
    )
    val = current_val if current_val in avail else avail[0]
    return [{"label": s, "value": s} for s in avail], val


@app.callback(
    Output("sessions-overview-chart", "figure"),
    Output("session-recap-banner", "children"),
    Output("session-matches-table", "children"),
    Output("session-players-table", "children"),
    Input("sel-session-detail", "value"),
    *GLOBAL_FILTER_INPUTS,
)
def update_tab_sessions(sel_sess, opus, types, sessions, postes, players, is_light):
    _, df = filter_dataframes(opus, types, sessions, postes, players)
    m_all = get_matches_df(df)
    if m_all.empty:
        return empty_figure("Aucune session disponible.", is_light), render_empty_state(), render_empty_state(), render_empty_state()

    s_df = (
        m_all.groupby(["Session_Num", "Session_ID", "Opus"], as_index=False)
        .agg(
            Victoires=("Resultat_Reel", lambda s: (s == "Victoire").sum()),
            Nuls=("Resultat_Reel", lambda s: (s == "Nul").sum()),
            Defaites=("Resultat_Reel", lambda s: (s == "Défaite").sum()),
        )
        .sort_values("Session_Num")
    )
    s_df["Label"] = s_df["Session_ID"] + " (" + s_df["Opus"] + ")"
    fig_s = go.Figure([
        go.Bar(x=s_df["Label"], y=s_df["Victoires"], name="Victoires", marker_color="#10B981"),
        go.Bar(x=s_df["Label"], y=s_df["Nuls"], name="Nuls", marker_color="#F59E0B"),
        go.Bar(x=s_df["Label"], y=s_df["Defaites"], name="Défaites", marker_color="#EF4444"),
    ])
    style_plotly(fig_s, is_light, height=250)
    fig_s.update_layout(barmode="stack", margin=dict(l=38, r=18, t=38, b=34))

    sdf = df[df["Session_Label"] == sel_sess] if sel_sess else df.iloc[0:0]
    if sdf.empty:
        return fig_s, render_empty_state("Aucune donnée sur cette session"), render_empty_state(), render_empty_state()

    sm = get_matches_df(sdf)
    sk = compute_collective_kpis(sm)
    p_stats = (
        sdf.groupby("Joueur", as_index=False)
        .agg(MJ=("ID_Match", "nunique"), Note=("Note", "mean"), B=("Buts", "sum"), PD=("Passes_D", "sum"), GA=("GA", "sum"), MOM=("MOM", "sum"))
        .sort_values(["Note", "MOM", "GA"], ascending=False)
    )
    mvp = p_stats.iloc[0]

    recap = html.Div([
        html.Div([
            html.Span(sel_sess, className="session-tag"),
            html.Div([
                html.Span(f"{sk['v']}V", className="text-win"), " • ",
                html.Span(f"{sk['n']}N", className="text-draw"), " • ",
                html.Span(f"{sk['d']}D", className="text-loss"),
            ], className="session-score-big"),
            html.Div(
                f"{sk['matchs']} matchs • {sk['winrate']:.1f}% Winrate • {sk['bp']}:{sk['bc']} Buts • Note éq. "
                + ("—" if pd.isna(sk["note_moy"]) else f"{sk['note_moy']:.2f}"),
                className="session-meta-row",
            ),
        ], className="session-bilan-box"),
        html.Div([
            html.Div([html.I(className="bi bi-award-fill"), " MVP DE LA SOIRÉE"], className="mvp-crown"),
            html.Div([
                render_player_avatar(mvp["Joueur"], size=54, border_color="#F59E0B"),
                html.Div([
                    html.Div(mvp["Joueur"], className="mvp-name"),
                    html.Div(f"Note {mvp['Note']:.2f} • {int(mvp['GA'])} G+A • {int(mvp['MOM'])} MOM ({int(mvp['MJ'])} m)", className="mvp-stats"),
                ]),
            ], className="mvp-body"),
        ], className="session-mvp-box"),
    ], className="session-recap-grid")

    m_rows = [html.Tr([
        html.Td(r["Date"].strftime("%H:%M") if pd.notna(r["Date"]) else "—", className="text-center"),
        html.Td(r["Adversaire"]),
        html.Td(r["Type"], className="text-center"),
        html.Td(r["Score"], className="text-center fw-bold"),
        html.Td(render_result_badge(r["Resultat_Reel"], bool(r["Is_RageQuit"])), className="text-center"),
        html.Td(render_rating_pill(r["Match_Team_Note"]), className="text-center"),
        html.Td(r["MOM_Player"]),
    ]) for _, r in sm.iterrows()]
    m_tbl = build_styled_table(
        [("Heure", "text-center"), ("Adversaire", ""), ("Comp.", "text-center"), ("Score", "text-center"), ("Rés.", "text-center"), ("Note", "text-center"), ("MOM", "")],
        m_rows,
    )

    p_rows = [html.Tr([
        html.Td(html.Div([render_player_avatar(r["Joueur"], 26), html.Span(r["Joueur"])], className="tbl-player-cell")),
        html.Td(int(r["MJ"]), className="text-center"),
        html.Td(render_rating_pill(r["Note"]), className="text-center"),
        html.Td(int(r["B"]), className="text-center"),
        html.Td(int(r["PD"]), className="text-center"),
        html.Td(int(r["MOM"]), className="text-center fw-bold text-draw"),
    ]) for _, r in p_stats.iterrows()]
    p_tbl = build_styled_table(
        [("Joueur", ""), ("MJ", "text-center"), ("Note", "text-center"), ("B", "text-center"), ("PD", "text-center"), ("MOM", "text-center")],
        p_rows,
    )

    return fig_s, recap, m_tbl, p_tbl


# ==============================================================================
# 13. CALLBACKS ONGLET 6 & 7 : ADVERSAIRES, HALL OF FAME & EXPORTS CSV
# ==============================================================================

@app.callback(
    Output("hof-cards-grid", "children"),
    Output("rivals-highlights", "children"),
    Output("opponents-table", "children"),
    Input("only-multi-rivals", "value"),
    Input("opp-search", "value"),
    *GLOBAL_FILTER_INPUTS,
)
def update_tab_hof(only_rivals, search_txt, opus, types, sessions, postes, players, is_light):
    ctx_df, df = filter_dataframes(opus, types, sessions, postes, players)
    m = get_matches_df(df)
    if df.empty or m.empty:
        return render_empty_state(), None, render_empty_state()

    st = compute_player_summary(df, get_matches_df(ctx_df))
    best_note = df[df["Note"].notna()].sort_values(["Note", "GA"], ascending=False).head(1)
    best_buts = df.sort_values(["Buts", "Note"], ascending=False).iloc[0]
    best_pd   = df.sort_values(["Passes_D", "Note"], ascending=False).iloc[0]
    best_arr  = df.sort_values(["Arrets", "Note"], ascending=False).iloc[0]
    top_sc    = st.sort_values("Buts", ascending=False).iloc[0]
    top_mom   = st.sort_values("MOM", ascending=False).iloc[0]
    top_red   = st.sort_values("Rouges", ascending=False).iloc[0]
    streaks   = compute_streaks(m["Resultat_Reel"].tolist())

    def hof_item(ico, accent, title, big_val, sub_txt, p_name=None):
        body = [render_player_avatar(p_name, 38, accent)] if p_name else []
        body.append(html.Div([html.Div(big_val, className="hof-val", style={"color": accent}), html.Div(sub_txt, className="hof-sub")]))
        return html.Div([
            html.Div([html.Span(title, className="hof-title"), html.I(className=f"bi {ico}", style={"color": accent})], className="hof-top"),
            html.Div(body, className="hof-main"),
        ], className="hof-card", style={"borderTop": f"2px solid {accent}"})

    bn_val = f"{best_note.iloc[0]['Note']:.1f} / 10" if not best_note.empty else "—"
    bn_sub = f"{best_note.iloc[0]['Joueur']} vs {best_note.iloc[0]['Adversaire']}" if not best_note.empty else ""
    bn_pl  = best_note.iloc[0]["Joueur"] if not best_note.empty else None

    hof_grid = html.Div([
        hof_item("bi-stars", "#38BDF8", "PLUS HAUTE NOTE (1 MATCH)", bn_val, bn_sub, bn_pl),
        hof_item("bi-fire", "#10B981", "RECORD BUTS (1 MATCH)", f"{int(best_buts['Buts'])} buts", f"{best_buts['Joueur']} vs {best_buts['Adversaire']} ({best_buts['Score']})", best_buts["Joueur"]),
        hof_item("bi-magic", "#A78BFA", "RECORD PASSES D. (1 MATCH)", f"{int(best_pd['Passes_D'])} passes D.", f"{best_pd['Joueur']} vs {best_pd['Adversaire']}", best_pd["Joueur"]),
        hof_item("bi-shield-fill", "#38BDF8", "MURAILLE (RECORD ARRÊTS)", f"{int(best_arr['Arrets'])} arrêts", f"{best_arr['Joueur']} vs {best_arr['Adversaire']}", best_arr["Joueur"]),
        hof_item("bi-bullseye", "#10B981", "SERIAL BUTEUR", f"{int(top_sc['Buts'])} buts", f"{top_sc['Joueur']} ({top_sc['Buts_PM']:.2f} buts/match)", top_sc["Joueur"]),
        hof_item("bi-award-fill", "#F59E0B", "ROI DES MOM", f"{int(top_mom['MOM'])} MOM", f"{top_mom['Joueur']} ({top_mom['MOM_Pct']:.1f}% des matchs)", top_mom["Joueur"]),
        hof_item("bi-exclamation-octagon-fill", "#EF4444", "ROI DES CARTONS ROUGES", f"{int(top_red['Rouges'])} rouges", f"{top_red['Joueur']} sur {int(top_red['Matchs'])} matchs", top_red["Joueur"]),
        hof_item("bi-lightning-charge-fill", "#F59E0B", "SÉRIE D'INVINCIBILITÉ", f"{streaks['max_unbeaten']} matchs", f"Record victoires consécutives : {streaks['max_win']}", None),
    ], className="hof-grid mt-2")

    m_d = m.assign(Diff=m["Buts_Pour"] - m["Buts_Contre"])
    carton = m_d[m_d["Resultat_Reel"] == "Victoire"].sort_values(["Diff", "Buts_Pour"], ascending=[False, False]).head(1)
    claque = m_d[m_d["Resultat_Reel"] == "Défaite"].sort_values(["Diff", "Buts_Contre"], ascending=[True, False]).head(1)
    bn_df  = (
        m_d.groupby("Adversaire", as_index=False)
        .agg(Def=("Resultat_Reel", lambda s: (s == "Défaite").sum()), MJ=("ID_Match", "count"), Diff=("Diff", "sum"))
    )
    bn_df = bn_df[bn_df["Def"] > 0].sort_values(["Def", "Diff"], ascending=[False, True]).head(1)

    highlights = dbc.Row([
        dbc.Col(html.Div([
            html.Span("PLUS GROS CARTON", className="kpi-label text-win"),
            html.Div(f"{carton.iloc[0]['Score']} vs {carton.iloc[0]['Adversaire']}" if not carton.empty else "—", className="hl-val"),
            html.Span(f"{fmt_fr_date(carton.iloc[0]['Date'])} • {carton.iloc[0]['Opus']}" if not carton.empty else "", className="kpi-foot"),
        ], className="fc-card highlight-box border-win h-100"), md=4, className="mb-3"),
        dbc.Col(html.Div([
            html.Span("PIRE DÉFAITE", className="kpi-label text-loss"),
            html.Div(f"{claque.iloc[0]['Score']} vs {claque.iloc[0]['Adversaire']}" if not claque.empty else "—", className="hl-val"),
            html.Span(f"{fmt_fr_date(claque.iloc[0]['Date'])} • {claque.iloc[0]['Opus']}" if not claque.empty else "", className="kpi-foot"),
        ], className="fc-card highlight-box border-loss h-100"), md=4, className="mb-3"),
        dbc.Col(html.Div([
            html.Span("BÊTE NOIRE", className="kpi-label text-draw"),
            html.Div(bn_df.iloc[0]["Adversaire"] if not bn_df.empty else "—", className="hl-val"),
            html.Span(f"{int(bn_df.iloc[0]['Def'])} défaite(s) sur {int(bn_df.iloc[0]['MJ'])} matchs (Diff {int(bn_df.iloc[0]['Diff']):+d})" if not bn_df.empty else "", className="kpi-foot"),
        ], className="fc-card highlight-box border-draw h-100"), md=4, className="mb-3"),
    ], className="mt-3")

    opp = (
        m.groupby("Adversaire", as_index=False)
        .agg(
            Confrontations=("ID_Match", "count"),
            V=("Resultat_Reel", lambda s: (s == "Victoire").sum()),
            N=("Resultat_Reel", lambda s: (s == "Nul").sum()),
            D=("Resultat_Reel", lambda s: (s == "Défaite").sum()),
            BP=("Buts_Pour", "sum"),
            BC=("Buts_Contre", "sum"),
            Derniere_Dt=("Date", "max"),
        )
    )
    opp["Winrate"] = (opp["V"] / opp["Confrontations"] * 100).round(1)
    opp["Diff"] = opp["BP"] - opp["BC"]
    opp = opp.sort_values(["Confrontations", "Winrate"], ascending=[False, False])

    if only_rivals:
        opp = opp[opp["Confrontations"] >= 2]
    if search_txt and search_txt.strip():
        opp = opp[opp["Adversaire"].str.contains(re.escape(search_txt.strip()), case=False, na=False)]

    if opp.empty:
        opp_ui = render_empty_state("Aucun adversaire ne correspond à ce filtre.")
    else:
        opp_rows = []
        for _, r in opp.iterrows():
            name_cell = [html.Span(r["Adversaire"], className="fw-semibold")]
            if r["Confrontations"] >= 2:
                name_cell.append(html.Span("RIVAL", className="rival-badge"))
            diff_cls = "text-win fw-bold" if r["Diff"] > 0 else ("text-loss fw-bold" if r["Diff"] < 0 else "text-muted")
            opp_rows.append(html.Tr([
                html.Td(html.Div(name_cell, className="d-flex align-items-center gap-2")),
                html.Td(int(r["Confrontations"]), className="text-center fw-bold text-cyan"),
                html.Td(int(r["V"]), className="text-center fw-semibold text-win"),
                html.Td(int(r["N"]), className="text-center fw-semibold text-draw"),
                html.Td(int(r["D"]), className="text-center fw-semibold text-loss"),
                html.Td(render_bar_cell(r["Winrate"], 100, "#10B981")),
                html.Td(int(r["BP"]), className="text-center"),
                html.Td(int(r["BC"]), className="text-center"),
                html.Td(f"{int(r['Diff']):+d}", className=f"text-center {diff_cls}"),
                html.Td(fmt_fr_date(r["Derniere_Dt"]), className="text-end"),
            ]))
        opp_ui = build_styled_table(
            [
                ("Club Adverse", ""), ("Matchs", "text-center"), ("V", "text-center"), ("N", "text-center"),
                ("D", "text-center"), ("Winrate", ""), ("BP", "text-center"), ("BC", "text-center"),
                ("Diff", "text-center"), ("Dernière Rencontre", "text-end"),
            ],
            opp_rows,
        )

    return hof_grid, highlights, opp_ui


@app.callback(
    Output("dl-filtered-csv", "data"),
    Input("btn-dl-filtered-csv", "n_clicks"),
    State("f-opus", "value"), State("f-type", "value"), State("f-sessions", "value"),
    State("f-postes", "value"), State("f-players", "value"),
    prevent_initial_call=True,
)
def download_filtered_csv(_, opus, types, sessions, postes, players):
    _, df = filter_dataframes(opus, types, sessions, postes, players)
    csv_str = "\ufeff" + df.to_csv(sep=";", index=False)
    return dict(content=csv_str, filename=f"FC_Pro_Analytics_{datetime.now():%Y%m%d}.csv")


@app.callback(
    Output("dl-filtered-csv-method", "data"),
    Input("btn-dl-filtered-csv-method", "n_clicks"),
    State("f-opus", "value"), State("f-type", "value"), State("f-sessions", "value"),
    State("f-postes", "value"), State("f-players", "value"),
    prevent_initial_call=True,
)
def download_filtered_csv_method(_, opus, types, sessions, postes, players):
    _, df = filter_dataframes(opus, types, sessions, postes, players)
    csv_str = "\ufeff" + df.to_csv(sep=";", index=False)
    return dict(content=csv_str, filename=f"FC_Pro_Analytics_{datetime.now():%Y%m%d}.csv")


@app.callback(
    Output("dl-methodology-csv", "data"),
    Input("btn-dl-methodology-csv", "n_clicks"),
    prevent_initial_call=True,
)
def download_methodology_csv(_):
    csv_str = "\ufeff" + METHODOLOGY_DF.to_csv(sep=";", index=False)
    return dict(content=csv_str, filename=f"Methodologie_ClubPro_{datetime.now():%Y%m%d}.csv")


# ==============================================================================
# 14. LANCEMENT EN LOCAL
# ==============================================================================

if __name__ == "__main__":
    app.run(debug=True)