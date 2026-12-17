import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
import numpy as np
import re
import html
import urllib.parse
import unicodedata
import os
import glob
import base64
import requests
from datetime import datetime, date, timedelta
import plotly.express as px
import folium
from streamlit_folium import st_folium
import random
from geopy.geocoders import Nominatim

geolocator = Nominatim(user_agent="raids_dingues_app_85_v2")

# ==============================================================================
# 1. CONFIGURATION DE LA PAGE
# ==============================================================================
st.set_page_config(
    page_title="Raids Dingues 85 - Suivi Courses",
    page_icon="🏃",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==============================================================================
# 2. CSS RESPONSIVE GLOBAL (DESKTOP + SMARTPHONE)
# ==============================================================================
st.markdown("""
<style>
    .block-container {
        padding-top: 1.1rem !important;
        padding-bottom: 1.5rem !important;
    }

    /* Bannière Club */
    .rd-banner {
        background: linear-gradient(135deg, #990d0d 0%, #7a0909 100%);
        color: #ffffff;
        padding: 18px 26px;
        border-radius: 10px;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
        box-shadow: 0 4px 12px rgba(153, 13, 13, 0.22);
    }
    .rd-banner-title {
        font-size: 30px;
        font-weight: 900;
        letter-spacing: 1.5px;
        line-height: 1.1;
        text-transform: uppercase;
    }
    .rd-banner-sub {
        font-size: 14.5px;
        font-weight: 500;
        margin-top: 5px;
        color: #f8fafc;
    }
    .rd-banner-desc {
        font-size: 12.5px;
        margin-top: 2px;
        color: #fecaca;
    }
    .rd-banner-logo img {
        max-height: 105px;
        width: auto;
        object-fit: contain;
    }

    /* Bandeau KPI compact en 1 ligne */
    .rd-kpi-bar {
        display: flex;
        justify-content: space-around;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px 14px;
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 8px 14px;
        margin-bottom: 10px;
        font-size: 13.5px;
        color: #1e293b;
    }
    .rd-kpi-sep { color: #cbd5e1; }

    /* Onglets confortables */
    button[data-baseweb="tab"] {
        font-size: 14px !important;
        font-weight: 600 !important;
        padding: 8px 13px !important;
    }

    /* Tableaux Agenda & Résultats (Desktop) */
    .rd-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
        background-color: #ffffff;
        border-radius: 8px;
        overflow: hidden;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }
    .rd-table th {
        background-color: #f8fafc;
        color: #475569;
        font-weight: 600;
        text-align: left;
        padding: 11px 14px;
        border-bottom: 2px solid #e2e8f0;
        white-space: nowrap;
    }
    .rd-table td {
        padding: 11px 14px;
        border-bottom: 1px solid #f1f5f9;
        vertical-align: top;
        color: #1e293b;
    }
    .rd-table tr:hover td { background-color: #f8fafc; }

    /* Badges & Boutons */
    .badge-j { display: inline-block; padding: 3px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; background-color: #eff6ff; color: #1d4ed8; white-space: nowrap; }
    .badge-urgent { background-color: #fef2f2; color: #dc2626; }
    .badge-count { display: inline-block; padding: 2px 9px; border-radius: 12px; font-weight: 700; font-size: 13px; background-color: #f1f5f9; color: #0f172a; }
    .btn-jyvais { display: inline-block; padding: 6px 12px; border-radius: 6px; background-color: #eff6ff; color: #1d4ed8 !important; text-decoration: none !important; font-weight: 600; font-size: 13px; white-space: nowrap; border: 1px solid #bfdbfe; }
    .btn-jyvais:hover { background-color: #dbeafe; }
    .badge-res { display: inline-block; padding: 2px 8px; border-radius: 6px; font-weight: 600; font-size: 12.5px; background-color: #f1f5f9; color: #0f172a; margin-left: 4px; }
    .badge-podium { background-color: #fef3c7; color: #92400e; border: 1px solid #fde68a; }
    .club-badge { display: inline-block; padding: 5px 11px; margin: 3px 5px 3px 0; border-radius: 20px; font-size: 13px; font-weight: 600; background-color: #fef2f2; color: #990d0d; border: 1px solid #fecaca; }

    /* ================== ADAPTATION SMARTPHONE (< 768px) ================== */
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.7rem !important;
            padding-right: 0.7rem !important;
            padding-top: 0.6rem !important;
        }
        .rd-banner {
            padding: 13px 15px;
            flex-wrap: nowrap;
        }
        .rd-banner-title { font-size: 19px; letter-spacing: 0.7px; }
        .rd-banner-sub { font-size: 12.5px; margin-top: 3px; }
        .rd-banner-desc { display: none; }
        .rd-banner-logo img { max-height: 58px; }
        .rd-kpi-bar { font-size: 12px; padding: 7px 8px; gap: 4px 8px; }
        .rd-kpi-sep { display: none; }

        input, select, textarea { font-size: 16px !important; }
        button[data-baseweb="tab"] { font-size: 13px !important; padding: 6px 9px !important; }

        /* Cartes verticales automatiques sur mobile */
        .rd-table, .rd-table tbody, .rd-table tr, .rd-table td {
            display: block;
            width: 100%;
            box-sizing: border-box;
        }
        .rd-table thead { display: none; }
        .rd-table { background: transparent; box-shadow: none; }
        .rd-table tr {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            margin-bottom: 11px;
            padding: 12px 14px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        }
        .rd-table td {
            padding: 4px 0 !important;
            border-bottom: none !important;
            text-align: left !important;
            min-width: 0 !important;
        }
        .rd-table td[data-label="Date"] { display: inline-block; width: auto; font-size: 13px; color: #475569; margin-right: 8px; }
        .rd-table td[data-label="Échéance"] { display: inline-block; width: auto; }
        .rd-table td[data-label="Course"] { margin-top: 5px; font-size: 15px; }
        .rd-table td[data-label="Discipline"] {
            display: inline-block;
            width: auto;
            font-size: 12px !important;
            background: #f1f5f9;
            padding: 2px 8px !important;
            border-radius: 6px;
            margin-top: 4px;
            margin-right: 6px;
        }
        .rd-table td[data-label="Inscrits"] { display: inline-block; width: auto; margin-top: 4px; }
        .rd-table td[data-label="Inscrits"]::before { content: "👥 "; font-size: 12px; }
        .rd-table td[data-label="Participants"],
        .rd-table td[data-label="Résultats"] {
            margin-top: 8px;
            padding-top: 8px !important;
            border-top: 1px dashed #e2e8f0 !important;
            font-size: 13.5px;
        }
        .rd-table td[data-label="Action"] { margin-top: 10px; }
        .btn-jyvais { display: block; text-align: center; width: 100%; padding: 8px 12px; font-size: 14px; }
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 3. CONSTANTES & UTILITAIRES
# ==============================================================================
DEPTS_NAMES = {
    "01": "Ain", "02": "Aisne", "03": "Allier", "04": "Alpes-de-Haute-Provence", "05": "Hautes-Alpes",
    "06": "Alpes-Maritimes", "07": "Ardèche", "08": "Ardennes", "09": "Ariège", "10": "Aube",
    "11": "Aude", "12": "Aveyron", "13": "Bouches-du-Rhône", "14": "Calvados", "15": "Cantal",
    "16": "Charente", "17": "Charente-Maritime", "18": "Cher", "19": "Corrèze", "2A": "Corse-du-Sud",
    "2B": "Haute-Corse", "21": "Côte-d'Or", "22": "Côtes-d'Armor", "23": "Creuse", "24": "Dordogne",
    "25": "Doubs", "26": "Drôme", "27": "Eure", "28": "Eure-et-Loir", "29": "Finistère",
    "30": "Gard", "31": "Haute-Garonne", "32": "Gers", "33": "Gironde", "34": "Hérault",
    "35": "Ille-et-Vilaine", "36": "Indre", "37": "Indre-et-Loire", "38": "Isère", "39": "Jura",
    "40": "Landes", "41": "Loir-et-Cher", "42": "Loire", "43": "Haute-Loire", "44": "Loire-Atlantique",
    "45": "Loiret", "46": "Lot", "47": "Lot-et-Garonne", "48": "Lozère", "49": "Maine-et-Loire",
    "50": "Manche", "51": "Marne", "52": "Haute-Marne", "53": "Mayenne", "54": "Meurthe-et-Moselle",
    "55": "Meuse", "56": "Morbihan", "57": "Moselle", "58": "Nièvre", "59": "Nord",
    "60": "Oise", "61": "Orne", "62": "Pas-de-Calais", "63": "Puy-de-Dôme", "64": "Pyrénées-Atlantiques",
    "65": "Hautes-Pyrénées", "66": "Pyrénées-Orientales", "67": "Bas-Rhin", "68": "Haut-Rhin", "69": "Rhône",
    "70": "Haute-Saône", "71": "Saône-et-Loire", "72": "Sarthe", "73": "Savoie", "74": "Haute-Savoie",
    "75": "Paris", "76": "Seine-Maritime", "77": "Seine-et-Marne", "78": "Yvelines", "79": "Deux-Sèvres",
    "80": "Somme", "81": "Tarn", "82": "Tarn-et-Garonne", "83": "Var", "84": "Vaucluse",
    "85": "Vendée", "86": "Vienne", "87": "Haute-Vienne", "88": "Vosges", "89": "Yonne",
    "90": "Territoire de Belfort", "91": "Essonne", "92": "Hauts-de-Seine", "93": "Seine-Saint-Denis",
    "94": "Val-de-Marne", "95": "Val-d'Oise", "971": "Guadeloupe", "972": "Martinique",
    "973": "Guyane", "974": "La Réunion", "976": "Mayotte"
}

MOIS_FR = {
    1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin",
    7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"
}

@st.cache_data(ttl=3600)
def load_geojson_depts():
    urls = [
        "https://geo.api.gouv.fr/departements?format=geojson&geometry=contour",
        "https://cdn.jsdelivr.net/gh/gregoiredavid/france-geojson@master/departements-version-simplifiee.geojson",
        "https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson"
    ]
    req_headers = {"User-Agent": "Mozilla/5.0"}
    for u in urls:
        try:
            r = requests.get(u, headers=req_headers, timeout=8)
            if r.status_code == 200:
                data = r.json()
                if "features" in data and len(data["features"]) > 0:
                    return data
        except Exception:
            continue
    raise RuntimeError("Données GeoJSON inaccessibles")

def strip_accents(text):
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize('NFD', text)
    return ''.join(c for c in text if unicodedata.category(c) != 'Mn').strip().upper()

def format_nom_prenom(nom_str, prenom_str=None):
    """Formate strictement en 'NOM Prénom' (NOM en majuscules, Prénom avec initiale majuscule)."""
    def cap_prenom(p):
        return re.sub(r"([a-zA-ZÀ-ÿ]+)", lambda m: m.group(1).capitalize(), str(p).strip())

    if prenom_str is not None:
        return f"{str(nom_str).strip().upper()} {cap_prenom(prenom_str)}".strip()

    raw = re.sub(r'\s+', ' ', str(nom_str).strip())
    if not raw or raw.lower() in ["nan", "none"]:
        return ""
    parts = raw.split(' ')
    if len(parts) == 1:
        return parts[0].upper()
    return f"{' '.join(parts[:-1]).upper()} {cap_prenom(parts[-1])}"

def normalize_course_key(name):
    if pd.isna(name):
        return ""
    s = strip_accents(str(name))
    return re.sub(r'[^A-Z0-9]', '', s)

def parse_french_date(val):
    if pd.isna(val):
        return pd.NaT
    s = str(val).strip()
    if not s or s.lower() in ['nan', 'none', 'nat']:
        return pd.NaT
    m = re.search(r'(\d{1,2})\s*(?:&|-|et|au)\s*(\d{1,2})/(\d{1,2})/(\d{4})', s, flags=re.IGNORECASE)
    if m:
        d1, d2, mo, yr = m.groups()
        try:
            return pd.Timestamp(year=int(yr), month=int(mo), day=int(d1))
        except Exception:
            pass
    m2 = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', s)
    if m2:
        d, mo, yr = m2.groups()
        try:
            return pd.Timestamp(year=int(yr), month=int(mo), day=int(d))
        except Exception:
            pass
    return pd.to_datetime(s, dayfirst=True, errors='coerce')

def extract_dept_code(row):
    for col in ['Département', 'Departement', 'Lieu']:
        if col in row and pd.notna(row[col]):
            val = str(row[col]).strip()
            if not val or '#N/A' in val.upper():
                continue
            m = re.search(r'\(([0-9]{1,3}|2[ABab])\)', val)
            if m:
                code = m.group(1).upper()
                return code.zfill(2) if code.isdigit() and len(code) == 1 else code
            m2 = re.match(r'^([0-9]{1,3}|2[ABab])\b', val)
            if m2:
                code = m2.group(1).upper()
                return code.zfill(2) if code.isdigit() and len(code) == 1 else code
    return None

def parse_km_from_distance(val):
    if pd.isna(val):
        return 0.0
    s = str(val).lower().strip()
    if not s or s in ['x', '?', 'nan', 'none', 'relais', 'ekiden']:
        return 0.0
    if 'marathon' in s and 'semi' not in s:
        return 42.195
    if 'semi' in s:
        return 21.1
    nums = re.findall(r'\d+(?:[.,]\d+)?', s)
    if nums:
        try:
            return float(nums[-1].replace(',', '.'))
        except Exception:
            return 0.0
    return 0.0
def extract_distances_list(detail_str):
    """Extrait la liste des distances en km présentes dans la colonne Détail (ex: '5 ou 12 Km' -> [5.0, 12.0])."""
    if pd.isna(detail_str) or not str(detail_str).strip():
        return []
    s = str(detail_str).lower()
    dists = []
    if 'marathon' in s and 'semi' not in s:
        dists.append(42.2)
    if 'semi' in s:
        dists.append(21.1)
    # On retire les durées (ex: 24h, 2h30) et les dénivelés (ex: 1200m d+, d+ 800)
    s_clean = re.sub(r'\d+\s*h\s*\d*', ' ', s)
    s_clean = re.sub(r'd\+\s*\d+|\d+\s*m\b', ' ', s_clean)
    for num in re.findall(r'\d+(?:[.,]\d+)?', s_clean):
        try:
            val = float(num.replace(',', '.'))
            if 1.0 <= val <= 300.0:
                dists.append(val)
        except Exception:
            pass
    return dists

def get_rank_number(res_str):
    if pd.isna(res_str) or not str(res_str).strip():
        return None
    val = str(res_str).strip()

    # 1. Recherche d'un podium féminin (ex: "1ère F", "2nde F", "3ème F", "2e Femme"...)
    m_femme = re.search(
        r'\b([123])\s*(?:er|ere|ère|e|eme|ème|nd|nde)?\s*(?:f|femme|fem|féminine|feminine)\b',
        val,
        flags=re.IGNORECASE
    )
    rank_f = int(m_femme.group(1)) if m_femme else None

    # 2. Recherche du classement scratch au début de la chaîne (ex: "1 / 120")
    m_scratch = re.search(r'^\s*(\d+)', val)
    rank_s = int(m_scratch.group(1)) if m_scratch else None

    # Si podium scratch (1, 2 ou 3) ET podium femme, on garde le meilleur rang
    if rank_f is not None and rank_s in [1, 2, 3]:
        return min(rank_f, rank_s)
    if rank_f is not None:
        return rank_f
    return rank_s

def format_resultat_avec_emoji(res_str):
    if pd.isna(res_str) or not str(res_str).strip():
        return ""
    val = str(res_str).strip()
    rank = get_rank_number(val)
    if rank == 1:
        return f"🥇 {val}"
    elif rank == 2:
        return f"🥈 {val}"
    elif rank == 3:
        return f"🥉 {val}"
    elif rank == 4:
        return f"🍫 {val}"
    return val

def format_gdrive_url(url):
    if not url:
        return url
    m = re.search(r'drive\.google\.com/(?:file/d/|open\?id=|uc\?id=)([a-zA-Z0-9_-]+)', url)
    if m:
        return f"https://lh3.googleusercontent.com/d/{m.group(1)}"
    return url

def get_lien_info_row(row):
    lien_web = str(row.get('Lien Web', '')).strip() if pd.notna(row.get('Lien Web')) else ""
    lien_col = str(row.get('Lien', '')).strip() if pd.notna(row.get('Lien')) else ""
    date_inscr = str(row.get('Date inscription', '')).strip() if pd.notna(row.get('Date inscription')) else ""
    combined = f"{lien_col} {date_inscr} {lien_web}".lower()
    if 'complet' in combined:
        return "", "complet"
    if 'clos' in combined:
        return "", "clos"
    for cand in [lien_web, lien_col]:
        if cand.startswith('http://') or cand.startswith('https://'):
            return cand, "url"
    return "", "none"

def get_event_image(row):
    for col in row.index:
        col_low = str(col).strip().lower()
        if any(mot in col_low for mot in ["affiche", "visuel", "image", "photo"]):
            raw_val = str(row[col]).strip()
            if raw_val and raw_val.lower() not in ["nan", "none", ""]:
                match_url = re.search(r'https?://[^\s\)\(\"\']+', raw_val)
                url_found = match_url.group(0) if match_url else None
                if url_found:
                    return format_gdrive_url(url_found)
    c_clean = strip_accents(str(row.get("Nom de la course", "")))
    if len(c_clean) > 3:
        candidats = (
            glob.glob("affiches/*.png") + glob.glob("affiches/*.jpg") + glob.glob("affiches/*.jpeg") +
            glob.glob("visuels/*.png") + glob.glob("visuels/*.jpg") + glob.glob("visuels/*.jpeg")
        )
        for f in candidats:
            if c_clean in strip_accents(os.path.basename(f)):
                return f
    return None

def get_img_base64(path_list):
    for p in path_list:
        if os.path.exists(p):
            with open(p, "rb") as f:
                ext = os.path.splitext(p)[1].lower().replace(".", "")
                mime = "jpeg" if ext in ["jpg", "jpeg"] else "png"
                return f"data:image/{mime};base64,{base64.b64encode(f.read()).decode()}"
    return None

def build_google_calendar_url(nom_course, date_dt, lieu, detail, url_site=""):
    if pd.isna(date_dt):
        return None
    d_start = date_dt.strftime("%Y%m%d")
    d_end = (date_dt + timedelta(days=1)).strftime("%Y%m%d")
    desc = f"Course : {nom_course}\nDétails : {detail}"
    if url_site:
        desc += f"\nSite officiel : {url_site}"
    params = {
        "action": "TEMPLATE",
        "text": f"🏃 {nom_course}",
        "dates": f"{d_start}/{d_end}",
        "location": str(lieu),
        "details": desc
    }
    return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(params)

def get_member_badges(df_m, df_c_meta):
    badges = []
    if df_m.empty:
        return badges
    nb_courses = len(df_m)
    max_km = df_m['Km_Calc'].max()
    nb_podiums = sum(1 for v in df_m['Resultat'] if get_rank_number(v) in [1, 2, 3])
    depts = df_m['Dept_Code'].dropna().nunique() if 'Dept_Code' in df_m.columns else 0
    cats = set(df_m['Catégorie'].dropna().astype(str).str.upper().tolist()) if 'Catégorie' in df_m.columns else set()

    if nb_courses >= 10:
        badges.append("🔥 Pilier du club (10+ courses)")
    elif nb_courses >= 5:
        badges.append("⭐ Régulier (5+ courses)")
    if max_km >= 42:
        badges.append("🦁 Marathonien / Ultra (42+ km)")
    if depts >= 3:
        badges.append(f"🧭 Globe-trotter ({depts} dépts)")
    if nb_podiums >= 1:
        badges.append(f"🏆 Podium x{nb_podiums}")
    if len(cats) >= 3:
        badges.append("🦎 Multi-terrains (3+ disciplines)")
    return badges
PAYS_CODES = {
    "ESP": "Spain", "ES": "Spain", "ESPAGNE": "Spain", "SPAIN": "Spain",
    "POR": "Portugal", "PT": "Portugal", "PORTUGAL": "Portugal",
    "ITA": "Italy", "IT": "Italy", "ITALIE": "Italy", "ITALY": "Italy",
    "SUI": "Switzerland", "CH": "Switzerland", "SUISSE": "Switzerland",
    "BEL": "Belgium", "BE": "Belgium", "BELGIQUE": "Belgium",
    "AND": "Andorra", "ANDORRE": "Andorra",
    "MAR": "Morocco", "MA": "Morocco", "MAROC": "Morocco",
    "GBR": "United Kingdom", "UK": "United Kingdom", "ANGLETERRE": "United Kingdom",
    "ALL": "Germany", "DE": "Germany", "ALLEMAGNE": "Germany",
    "LUX": "Luxembourg", "LU": "Luxembourg",
    "PB": "Netherlands", "NL": "Netherlands", "PAYS-BAS": "Netherlands"
}

def normalize_lieu(lieu):
    if not lieu or pd.isna(lieu):
        return ""
    text = str(lieu).split('(')[0].replace('\xa0', ' ').replace('-', ' ').replace('/', ' ')
    text = unicodedata.normalize('NFD', text)
    text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
    text = re.sub(r'\bST\b', 'SAINT', text)
    text = re.sub(r'\bSTE\b', 'SAINTE', text)
    return re.sub(r'\s+', ' ', text).strip().upper()

def parse_lieu_details(lieu_str):
    if pd.isna(lieu_str) or not str(lieu_str).strip():
        return "", None, "France"
    raw = str(lieu_str).strip()
    match = re.search(r'\(([^)\s]+)\)?', raw)
    code = match.group(1).strip().upper() if match else None
    ville = raw.split('(')[0].replace('\xa0', ' ').strip()
    ville_clean = re.sub(r'\b[Ss][Tt]\b\.?', 'Saint', ville)
    ville_clean = re.sub(r'\b[Ss][Tt][Ee]\b\.?', 'Sainte', ville_clean).replace('/', ' sur ')
    ville_clean = re.sub(r'\s+', ' ', ville_clean).strip()
    if code in PAYS_CODES:
        return ville_clean, None, PAYS_CODES[code]
    if code and re.match(r'^(\d{1,3}|2A|2B)$', code):
        return ville_clean, (code.zfill(2) if code.isdigit() and len(code) == 1 else code), "France"
    return ville_clean, None, "France"

def parse_gps_override(row):
    if row is None:
        return None, None
    for col in row.index:
        if str(col).strip().lower() in ["gps", "coordonnees", "coordonnées", "lat_lon", "latlon"]:
            val = str(row[col]).strip()
            if val and val.lower() not in ["nan", "none", ""]:
                nums = re.findall(r'-?\d+\.\d+', val.replace(',', '.'))
                if len(nums) >= 2:
                    lat, lon = float(nums[0]), float(nums[1])
                    if -90 <= lat <= 90 and -180 <= lon <= 180:
                        return lat, lon
    return None, None

def get_icon_details(cat_course):
    c = str(cat_course).upper()
    if "ORIENTATION" in c or "RAID" in c:
        return "compass", "fa"
    elif "TRAIL" in c or "NATURE" in c:
        return "tree", "fa"
    elif "ROUTE" in c or "MARATHON" in c:
        return "road", "fa"
    elif "TRIATHLON" in c or "SWIMRUN" in c or "BIKE" in c or "MULTISPORT" in c:
        return "bicycle", "fa"
    elif "RANDO" in c or "MARCHE" in c:
        return "blind", "fa"
    return "flag", "fa"

@st.cache_resource
def get_runtime_geo_cache_v3():
    return {}

runtime_geo_cache = get_runtime_geo_cache_v3()

def query_ban_strict(ville_q, dept):
    query_str = f"{ville_q} {dept}".strip() if dept else ville_q
    for place_type in ["municipality", None]:
        try:
            params = {"q": query_str, "limit": 5}
            if place_type:
                params["type"] = place_type
            resp = requests.get("https://api-adresse.data.gouv.fr/search/", params=params, timeout=3)
            if resp.status_code == 200:
                for feat in resp.json().get("features", []):
                    props = feat.get("properties", {})
                    if props.get("score", 0) < 0.45:
                        continue
                    if dept and not (str(props.get("context", "")).startswith(dept) or str(props.get("postcode", "")).startswith(dept)):
                        continue
                    lon, lat = feat["geometry"]["coordinates"]
                    return lat, lon
        except Exception:
            pass
    return None, None

COORDS_VILLES_RAW = {
    ("FOURAS", "France"): (45.9875, -1.0936),
    ("MAILLEZAIS", "France"): (46.3725, -0.7383),
    ("LA ROCHELLE", "France"): (46.1603, -1.1511),
    ("LES MATHES", "France"): (45.7183, -1.1472),
    ("LES MATHES LA PALMYRE", "France"): (45.6844, -1.1764),
    ("LA PALMYRE", "France"): (45.6844, -1.1764),
    ("BRESSUIRE", "France"): (46.8406, -0.4939),
    ("POUFFONDS", "France"): (46.1736, -0.1558),
    ("SAINT LAURENT SUR SEVRE", "France"): (46.9583, -0.8931),
    ("PARIS", "France"): (48.8566, 2.3522),
    ("LUCS SUR BOULOGNE", "France"): (46.8439, -1.4939),
    ("LES LUCS SUR BOULOGNE", "France"): (46.8439, -1.4939),
    ("NUEIL LES AUBIERS", "France"): (46.9372, -0.5897),
    ("LA CHAPELLE DES POTS", "France"): (45.7608, -0.5408),
    ("AIGONNAY", "France"): (46.3411, -0.2447),
    ("FONTENAY LE COMTE", "France"): (46.4667, -0.8000),
    ("SAIVRES", "France"): (46.4250, -0.2319),
    ("SAINTE SOULLE", "France"): (46.1856, -1.0117),
    ("CUGAND", "France"): (47.0628, -1.2542),
    ("SAINT MAIXENT L'ECOLE", "France"): (46.4117, -0.2078),
    ("CHAPELLE SAINT LAURENT", "France"): (46.8147, -0.4786),
    ("ARCHINGEAY", "France"): (45.9328, -0.6558),
    ("MERVENT", "France"): (46.5228, -0.7553),
    ("VALLET", "France"): (47.1611, -1.2658),
    ("AIGONDIGNE", "France"): (46.3486, -0.2883),
    ("BOURNEZEAU", "France"): (46.6358, -1.1689),
    ("VINCENNES", "France"): (48.8475, 2.4392),
    ("ISSY LES MOULINEAUX", "France"): (48.8239, 2.2703),
    ("CHAMPDENIERS", "France"): (46.4842, -0.4028),
    ("CHAUCHE", "France"): (46.8308, -1.2694),
    ("CHARENTON LE PONT", "France"): (48.8222, 2.4144),
    ("AIGREFEUILLE D'AUNIS", "France"): (46.1181, -0.9328),
    ("BOISSIERE DE MONTAIGU", "France"): (46.9806, -1.1917),
    ("VOLVIC", "France"): (45.8711, 3.0372),
    ("SAINT JEAN DE MONTS", "France"): (46.7922, -2.0603),
    ("MORTAGNE SEVRE", "France"): (46.9931, -0.9542),
    ("MORTAGNE SUR SEVRE", "France"): (46.9931, -0.9542),
    ("ROCHEFORT", "France"): (45.9428, -0.9631),
    ("SAINT MARTIN DES NOYERS", "France"): (46.7239, -1.1783),
    ("LONGEVILLE SUR MER", "France"): (46.4239, -1.4889),
    ("LA GAUBRETIERE", "France"): (46.9458, -1.0664),
    ("BEAULIEU SOUS LA ROCHE", "France"): (46.6764, -1.6094),
    ("SAUMUR", "France"): (47.2603, -0.0769),
    ("L'OIE", "France"): (46.7981, -1.1325),
    ("SAINT HILAIRE DE RIEZ", "France"): (46.7214, -1.9453),
    ("POUZAUGES", "France"): (46.7833, -0.8333),
    ("VENAUSAULT", "France"): (46.6858, -1.5125),
    ("VENANSAULT", "France"): (46.6858, -1.5125),
    ("NIORT", "France"): (46.3237, -0.4648),
    ("LUCON", "France"): (46.4550, -1.1664),
    ("LA TRANCHE MER", "France"): (46.3439, -1.4389),
    ("LA TRANCHE SUR MER", "France"): (46.3439, -1.4389),
    ("NOIRMOUTIER", "France"): (47.0003, -2.2417),
    ("NOIRMOUTIER EN ILE", "France"): (47.0003, -2.2417),
    ("LES SABLES D'OLONNES", "France"): (46.4972, -1.7833),
    ("LES SABLES D'OLONNE", "France"): (46.4972, -1.7833),
    ("PARTHENAY", "France"): (46.6486, -0.2483),
    ("LA ROCHE SUR YON", "France"): (46.6705, -1.4265),
    ("CHATELAILLON PLAGE", "France"): (46.0728, -1.0881),
    ("CHATELAILLON", "France"): (46.0728, -1.0881),
    ("LES HERBIERS", "France"): (46.8681, -1.0094),
    ("NANTES", "France"): (47.2181, -1.5536),
    ("CHANTONNAY", "France"): (46.6881, -1.0506),
    ("MONTAIGU", "France"): (46.9739, -1.3125),
    ("AIRVAULT", "France"): (46.8267, -0.1389),
    ("TALMONT SAINT HILAIRE", "France"): (46.4683, -1.6186),
    ("SAINTE NEOMAYE", "France"): (46.3719, -0.2589),
    ("MAGNE", "France"): (46.3153, -0.5461),
    ("CROZON", "France"): (48.2464, -4.4894),
    ("CARCANS", "France"): (45.0783, -1.0456),
    ("TIFFAUGES", "France"): (47.0142, -1.1114),
    ("MAULEON", "France"): (46.9213, -0.7497),
    ("LE POIRE SUR VIE", "France"): (46.7672, -1.5017),
    ("VIX", "France"): (46.3631, -0.8542),
    ("SAINTE FOY", "France"): (46.5372, -1.5647),
    ("COURS", "France"): (46.7328, -0.4967),
    ("VIEILLE AURE", "France"): (42.8286, 0.3242),
    ("VIELLE AURE", "France"): (42.8286, 0.3242),
    ("LAVELANET", "France"): (42.9300, 1.8492),
    ("CHEFFOIS", "France"): (46.6692, -0.7892),
    ("FUTUROSCOPE", "France"): (46.6700, 0.3600),
    ("SAINT MALO", "France"): (48.6493, -2.0257),
    ("BARBATRE", "France"): (46.9450, -2.1810),
    ("POULDREUZIC", "France"): (47.9525, -4.3606),
    ("PORNIC", "France"): (47.1147, -2.1031),
    ("CHAVAGNES EN PAILLERS", "France"): (46.8925, -1.2514),
    ("LE CHATEAU D'OLERON", "France"): (45.8858, -1.1947),
    ("CHATEAU D'OLERON", "France"): (45.8858, -1.1947),
    ("ARGENTON LES VALLEES", "France"): (46.9850, -0.4492),
    ("ARGENTONNAY", "France"): (46.9850, -0.4492),
    ("SAINTE RADEGONDE DES NOYERS", "France"): (46.3761, -1.0603),
    ("L'ORBRIE", "France"): (46.4892, -0.7850),
    ("AUCHAY SUR VENDEE", "France"): (46.4533, -0.8578),
    ("SAINT MICHEL LE CLOUCQ", "France"): (46.4856, -0.7528),
    ("BREUIL BARRET", "France"): (46.6525, -0.7447),
    ("VALENCE", "Spain"): (39.4699, -0.3763),
    ("VALENCIA", "Spain"): (39.4699, -0.3763),
    ("MAJORQUE", "Spain"): (39.6953, 3.0176),
    ("MALLORCA", "Spain"): (39.6953, 3.0176),
    ("PALMA DE MAJORQUE", "Spain"): (39.5696, 2.6502),
    ("SERRA DE TRAMUNTANA", "Spain"): (39.7500, 2.7500),
    ("SOLLER", "Spain"): (39.7662, 2.7152),
    ("POLLENCA", "Spain"): (39.8772, 3.0163)
}

COORDS_VILLES = {(normalize_lieu(k[0]), k[1]): v for k, v in COORDS_VILLES_RAW.items()}

def get_coords_expert(lieu_str, row=None):
    lat_ov, lon_ov = parse_gps_override(row)
    if lat_ov is not None and lon_ov is not None:
        return lat_ov, lon_ov, "📍 Colonne GPS (Sheet)"
    if not lieu_str or pd.isna(lieu_str):
        return None, None, "❌ Lieu vide"
    ville_clean, dept, pays = parse_lieu_details(lieu_str)
    key_norm = normalize_lieu(ville_clean)
    if not key_norm or key_norm.startswith('?') or key_norm.startswith('#'):
        return None, None, "❌ Lieu inconnu (??)"
    if (key_norm, pays) in COORDS_VILLES:
        lat, lon = COORDS_VILLES[(key_norm, pays)]
        return lat, lon, "✅ Base locale vérifiée"
    cache_key = (key_norm, dept or "", pays)
    if cache_key in runtime_geo_cache:
        return runtime_geo_cache[cache_key]
    if pays == "France":
        lat, lon = query_ban_strict(ville_clean, dept)
        if lat and lon:
            runtime_geo_cache[cache_key] = (lat, lon, "🇫🇷 API État (vérifié)")
            return lat, lon, "🇫🇷 API État (vérifié)"
    try:
        q = f"{ville_clean}, {DEPTS_NAMES.get(dept, '')}, France" if (pays == "France" and dept) else f"{ville_clean}, {pays}"
        loc = geolocator.geocode(q, timeout=3)
        if loc:
            runtime_geo_cache[cache_key] = (loc.latitude, loc.longitude, f"🌍 OpenStreetMap ({pays})")
            return loc.latitude, loc.longitude, f"🌍 OpenStreetMap ({pays})"
    except Exception:
        pass
    return None, None, f"❌ Introuvable ({ville_clean}, {pays})"
    
# ==============================================================================
# 4. CONNEXION & CHARGEMENT DES DONNÉES (OPTIMISÉ TTL=300)
# ==============================================================================
conn = st.connection("gsheets", type=GSheetsConnection)

@st.cache_data(ttl=300)
def load_all_data():
    dfs_courses = []
    for sheet_name, default_year in [("BDD 2026", "2026"), ("BDD 2027", "2027")]:
        try:
            df_tmp = pd.DataFrame()
            for h in [5, 0, 1, 4]:
                try:
                    cand = conn.read(worksheet=sheet_name, header=h, ttl=0)
                    if cand is not None and not cand.empty and any("nom" in str(c).lower() and "course" in str(c).lower() for c in cand.columns):
                        df_tmp = cand
                        break
                except Exception:
                    continue
            if df_tmp is None or df_tmp.empty:
                continue
            df_tmp = df_tmp.dropna(how='all').copy()
            col_map = {}
            for c in df_tmp.columns:
                cl = str(c).strip().lower()
                if cl == 'date':
                    col_map[c] = 'Date'
                elif 'nom' in cl and 'course' in cl:
                    col_map[c] = 'Nom de la course'
                elif cl == 'nom':
                    col_map[c] = 'Nom de la course'
                elif 'type' in cl:
                    col_map[c] = 'Catégorie'
                elif 'lieu' in cl:
                    col_map[c] = 'Lieu'
                elif 'département' in cl or 'departement' in cl:
                    col_map[c] = 'Département'
                elif 'détail' in cl or 'detail' in cl:
                    col_map[c] = 'Détail'
                elif 'inscription' in cl:
                    col_map[c] = 'Date inscription'
                elif 'web' in cl:
                    col_map[c] = 'Lien Web'
                elif cl == 'lien':
                    col_map[c] = 'Lien'
                elif any(m in cl for m in ['affiche', 'image', 'poster', 'visuel']):
                    col_map[c] = 'Affiche'
            df_tmp = df_tmp.rename(columns=col_map)
            df_tmp = df_tmp.loc[:, ~df_tmp.columns.duplicated()].copy()
            if 'Nom de la course' in df_tmp.columns:
                df_tmp = df_tmp[df_tmp['Nom de la course'].notna()].copy()
                df_tmp = df_tmp[~df_tmp['Nom de la course'].astype(str).str.strip().isin(['', '#N/A', 'nan'])].copy()
                df_tmp['Source_Sheet'] = sheet_name
                df_tmp['Annee_Sheet'] = default_year
                dfs_courses.append(df_tmp)
        except Exception:
            pass

    if dfs_courses:
        dfs_courses = [d.loc[:, ~d.columns.duplicated()].copy() for d in dfs_courses]
        df_c = pd.concat(dfs_courses, ignore_index=True)
    else:
        df_c = pd.DataFrame(columns=['Date', 'Nom de la course', 'Catégorie', 'Lieu', 'Département', 'Détail', 'Date inscription', 'Lien', 'Lien Web', 'Affiche'])

    for req_col in ['Date', 'Nom de la course', 'Catégorie', 'Lieu', 'Département', 'Détail', 'Date inscription', 'Lien', 'Lien Web', 'Affiche']:
        if req_col not in df_c.columns:
            df_c[req_col] = ""

    df_c['Date_dt'] = pd.to_datetime(df_c['Date'].apply(parse_french_date), errors='coerce')
    df_c['Annee'] = df_c['Date_dt'].dt.year.fillna(pd.to_numeric(df_c['Annee_Sheet'], errors='coerce')).fillna(2026).astype(int).astype(str)
    df_c['Course_Key'] = df_c['Nom de la course'].apply(normalize_course_key)
    df_c['Dept_Code'] = df_c.apply(extract_dept_code, axis=1)
    df_c['Catégorie'] = df_c['Catégorie'].fillna('AUTRE').astype(str).str.strip().str.upper()
    df_c.loc[df_c['Catégorie'].isin(['', 'NAN', 'NONE', '#N/A']), 'Catégorie'] = 'AUTRE'
    df_c['Lieu'] = df_c['Lieu'].fillna('').astype(str).str.strip()
    df_c['Label_Unique'] = df_c.apply(
        lambda r: f"{str(r['Nom de la course']).strip()} ({r['Annee']}) - {r['Date_dt'].strftime('%d/%m/%Y') if pd.notna(r['Date_dt']) else str(r['Date'])}",
        axis=1
    )
    df_c = df_c.drop_duplicates(subset=['Course_Key', 'Annee', 'Date']).reset_index(drop=True)

    # Chargement PARTICIPATIONS
    try:
        df_p_raw = conn.read(worksheet="PARTICIPATIONS", ttl=0)
        if df_p_raw is None or df_p_raw.empty:
            df_p_raw = pd.DataFrame(columns=["Horodatage", "Date", "Lieu", "Nom_Membre", "Nom_Course", "Distance", "Statut", "Resultat"])
    except Exception:
        df_p_raw = pd.DataFrame(columns=["Horodatage", "Date", "Lieu", "Nom_Membre", "Nom_Course", "Distance", "Statut", "Resultat"])

    df_p = df_p_raw.dropna(how='all').copy()
    for col in ["Horodatage", "Date", "Lieu", "Nom_Membre", "Nom_Course", "Distance", "Statut", "Resultat"]:
        if col not in df_p.columns:
            df_p[col] = ""

    df_p['Date_dt'] = pd.to_datetime(df_p['Date'].apply(parse_french_date), errors='coerce')
    df_p['Annee'] = df_p['Date_dt'].dt.year.fillna(2026).astype(int).astype(str)
    df_p['Course_Key'] = df_p['Nom_Course'].apply(normalize_course_key)
    df_p['Km_Calc'] = df_p['Distance'].apply(parse_km_from_distance)

    # Lecture ciblée de l'onglet MEMBRES (1 seul appel réseau au lieu de 7)
    membres_dict = {}
    sexe_dict = {}
    try:
        df_m = conn.read(worksheet="MEMBRES", ttl=0)
        if df_m is not None and not df_m.empty:
            col_nom = next((c for c in df_m.columns if str(c).strip().upper() == "NOM"), df_m.columns[0])
            col_prenom = next((c for c in df_m.columns if "PRENOM" in strip_accents(str(c))), None)
            col_sexe = next((c for c in df_m.columns if "SEXE" in strip_accents(str(c))), None)
            for _, rm in df_m.iterrows():
                if col_prenom:
                    n_fmt = format_nom_prenom(rm[col_nom], rm[col_prenom])
                else:
                    n_fmt = format_nom_prenom(rm[col_nom])
                k = strip_accents(n_fmt)
                if k and k not in ["", "NAN", "NONE"]:
                    membres_dict[k] = n_fmt
                    if col_sexe:
                        sexe_dict[k] = str(rm[col_sexe]).strip().upper()
    except Exception:
        pass

    # Complément & normalisation uniforme des noms dans PARTICIPATIONS
    def norm_membre_part(val):
        m_fmt = format_nom_prenom(val)
        k = strip_accents(m_fmt)
        if k and k not in ["", "NAN", "NONE", "COURSE NON TROUVEE"]:
            if k not in membres_dict:
                membres_dict[k] = m_fmt
            return membres_dict[k]
        return m_fmt

    df_p['Nom_Membre'] = df_p['Nom_Membre'].apply(norm_membre_part)
    membres = sorted(membres_dict.values(), key=lambda x: strip_accents(x))

    return df_c, df_p, df_p_raw, membres, sexe_dict

df_courses_all, df_participations_all, df_participations_raw, liste_membres, sexe_dict = load_all_data()

def append_participation(row_dict):
    """Met à jour la ligne existante si le membre est déjà inscrit sur cette course, sinon l'ajoute."""
    try:
        df_fresh = conn.read(worksheet="PARTICIPATIONS", ttl=0)
        if df_fresh is None or df_fresh.empty:
            df_fresh = df_participations_raw.copy()
    except Exception:
        df_fresh = df_participations_raw.copy()

    # Nettoyage des colonnes calculées éventuelles
    cols_drop = [c for c in ['Km_Calc', 'Course_Key', 'Date_dt', 'Annee'] if c in df_fresh.columns]
    if cols_drop:
        df_fresh = df_fresh.drop(columns=cols_drop)

    # Clé de comparaison : même membre (sans accents/casse) + même course
    membre_new_key = strip_accents(format_nom_prenom(row_dict.get("Nom_Membre", "")))
    course_new_key = normalize_course_key(row_dict.get("Nom_Course", ""))
    date_new_str = str(row_dict.get("Date", "")).strip()

    mask_exist = pd.Series(False, index=df_fresh.index)
    if not df_fresh.empty and "Nom_Membre" in df_fresh.columns and "Nom_Course" in df_fresh.columns:
        m_keys = df_fresh["Nom_Membre"].fillna("").astype(str).apply(lambda x: strip_accents(format_nom_prenom(x)))
        c_keys = df_fresh["Nom_Course"].fillna("").astype(str).apply(normalize_course_key)
        d_keys = df_fresh["Date"].fillna("").astype(str).str.strip() if "Date" in df_fresh.columns else pd.Series("", index=df_fresh.index)
        mask_exist = (m_keys == membre_new_key) & (c_keys == course_new_key) & (d_keys == date_new_str)

    if mask_exist.any():
        idx = df_fresh[mask_exist].index[0]
        df_fresh.loc[idx, "Horodatage"] = row_dict.get("Horodatage", df_fresh.loc[idx, "Horodatage"])
        if str(row_dict.get("Distance", "")).strip():
            df_fresh.loc[idx, "Distance"] = row_dict["Distance"]
        if str(row_dict.get("Statut", "")).strip():
            df_fresh.loc[idx, "Statut"] = row_dict["Statut"]
        if str(row_dict.get("Resultat", "")).strip():
            df_fresh.loc[idx, "Resultat"] = row_dict["Resultat"]
        df_upd = df_fresh
    else:
        df_upd = pd.concat([df_fresh, pd.DataFrame([row_dict])], ignore_index=True)

    conn.update(worksheet="PARTICIPATIONS", data=df_upd)
    st.cache_data.clear()

# ==============================================================================
# 5. BARRE LATÉRALE DISCRÈTE (ASTUCE INSTALLATION MOBILE)
# ==============================================================================
st.sidebar.title("📱 Installer l'appli")
st.sidebar.info(
    "• **iPhone (Safari)** : Partager → *Sur l'écran d'accueil*\n\n"
    "• **Android (Chrome)** : Menu `⋮` → *Ajouter à l'écran d'accueil*\n\n"
    "• **PC (Chrome/Edge)** : Menu `⋮` → *Installer la page en tant qu'application*"
)

# ==============================================================================
# 6. BANDEAU CLUB, SÉLECTEUR DE SAISON & KPI COMPACT
# ==============================================================================
choix_saison_ui = st.radio(
    "Saison affichée :",
    ["Toutes (2026 & 2027)", "2026", "2027"],
    horizontal=True,
    label_visibility="collapsed"
)

if choix_saison_ui == "2026":
    saisons_sel = ["2026"]
elif choix_saison_ui == "2027":
    saisons_sel = ["2027"]
else:
    saisons_sel = ["2026", "2027"]

df_courses = df_courses_all[df_courses_all['Annee'].isin(saisons_sel)].copy()
df_participations = df_participations_all[df_participations_all['Annee'].isin(saisons_sel)].copy()
titre_annees = " & ".join(saisons_sel)

logo_b64 = get_img_base64(["logo_rd85.png", "logo_rd85.jpg", "logo.png", "logo.jpg"])
logo_html = (
    f'<img src="{logo_b64}" alt="Logo Raids Dingues 85"/>'
    if logo_b64 else
    '<div style="font-size: 46px; line-height: 1; text-align: center;">🧭</div>'
)

st.markdown(f"""
<div class="rd-banner">
    <div>
        <div class="rd-banner-title">LES RAIDS DINGUES 85</div>
        <div class="rd-banner-sub">Suivi des courses — Saison {titre_annees}</div>
        <div class="rd-banner-desc">Association Sport Nature dans le sud-Vendée • Calendrier, Carte &amp; Résultats</div>
    </div>
    <div class="rd-banner-logo">{logo_html}</div>
</div>
""", unsafe_allow_html=True)

# Gestion du paramètre d'URL ?course=...
liste_labels_all = df_courses['Label_Unique'].tolist()
course_url = st.query_params.get("course", None)
if course_url:
    if course_url in liste_labels_all:
        st.session_state["course_jyvais_direct"] = course_url
        st.session_state["sb_course_fiche"] = course_url
    st.query_params.clear()

# Indicateurs clés sur 1 ligne discrète
today_dt = pd.Timestamp(datetime.now().date())
df_part_a_date = df_participations[
    (df_participations['Date_dt'].notna()) &
    (df_participations['Date_dt'] <= today_dt)
].copy()
df_c_meta = df_courses[['Course_Key', 'Annee', 'Dept_Code', 'Catégorie']].drop_duplicates(subset=['Course_Key', 'Annee'])
df_merged_kpi = pd.merge(df_part_a_date, df_c_meta, on=['Course_Key', 'Annee'], how='left')
kpi_events = df_merged_kpi.drop_duplicates(subset=['Course_Key', 'Annee', 'Date']).shape[0]
kpi_inscr = len(df_part_a_date)
kpi_depts = df_merged_kpi['Dept_Code'].dropna().nunique()

st.markdown(f"""
<div class="rd-kpi-bar">
    <span>📅 <b>{kpi_events}</b> événements courus</span>
    <span class="rd-kpi-sep">•</span>
    <span>✍️ <b>{kpi_inscr}</b> inscriptions à date</span>
    <span class="rd-kpi-sep">•</span>
    <span>🗺️ <b>{kpi_depts}</b> départements</span>
</div>
""", unsafe_allow_html=True)

# ==============================================================================
# 7. ONGLETS (LIBELLÉS COURTS POUR SMARTPHONE)
# ==============================================================================
tab_agenda, tab_resultats, tab_fiche, tab_cal, tab_carte, tab_membre, tab_classement, tab_stats_glob, tab_ajout = st.tabs([
    "🏃 Agenda",
    "🏅 Résultats",
    "📋 Courses",
    "📅 Calendrier",
    "🗺️ Carte",
    "👤 Membres",
    "🏆 Km",
    "📊 Stats",
    "➕ Proposer"
])

# ==============================================================================
# TAB 1 : AGENDA CLUB (CARTES MOBILES + ENCART EXPRESS "J'Y VAIS")
# ==============================================================================
with tab_agenda:
    st.subheader(f"🏃 Prochaines sorties ({titre_annees})")

    # Encart express déclenché par le bouton "🙋‍♂️ J'y vais"
    if st.session_state.get("course_jyvais_direct") in liste_labels_all:
        c_dir = st.session_state["course_jyvais_direct"]
        inf_dir = df_courses[df_courses["Label_Unique"] == c_dir].iloc[0]
        url_dir, stat_dir = get_lien_info_row(inf_dir)

        with st.container(border=True):
            c_td, c_xd = st.columns([5, 1])
            with c_td:
                st.markdown(f"### 🙋‍♂️ J'y vais : **{inf_dir['Nom de la course']}**")
                st.caption(f"📍 {inf_dir['Lieu']} • 🗓 {inf_dir['Date']} • 🏷️ {inf_dir['Catégorie']}")
            with c_xd:
                if st.button("✖ Fermer", key="close_jyvais_dir"):
                    del st.session_state["course_jyvais_direct"]
                    st.rerun()

            if stat_dir == "url":
                st.warning(f"ℹ️ Suivi club uniquement — pensez à réserver votre dossard : [Site organisateur ↗️]({url_dir})")
            elif stat_dir == "complet":
                st.error("🛑 Course affichée COMPLET chez l'organisateur.")

            with st.form("form_jyvais_direct"):
                col_jd1, col_jd2 = st.columns([1.5, 1])
                with col_jd1:
                    nom_dir = st.selectbox("Ton Nom / Prénom :", liste_membres, key="sel_nom_dir") if liste_membres else st.text_input("Prénom et Nom :", key="txt_nom_dir")
                with col_jd2:
                    dist_dir = st.text_input("Distance (ex : 15 km) :", key="dist_dir")
                if st.form_submit_button("✅ Enregistrer ma participation", width="stretch") and nom_dir:
                    append_participation({
                        "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"),
                        "Date": str(inf_dir['Date']),
                        "Lieu": str(inf_dir['Lieu']),
                        "Nom_Membre": str(nom_dir),
                        "Nom_Course": str(inf_dir['Nom de la course']),
                        "Distance": str(dist_dir),
                        "Statut": "Inscrit",
                        "Resultat": ""
                    })
                    del st.session_state["course_jyvais_direct"]
                    st.success(f"Merci {nom_dir} ! Ta participation est enregistrée.")
                    st.rerun()

    today_date = datetime.now().date()
    courses_futures = df_courses[
        (df_courses['Date_dt'].notna()) &
        (df_courses['Date_dt'].dt.date >= today_date)
    ].sort_values(by=['Date_dt', 'Nom de la course']).copy()

    agenda_rows = []
    for _, c_row in courses_futures.iterrows():
        inscrits_df = df_participations[
            (df_participations['Course_Key'] == c_row['Course_Key']) &
            (df_participations['Annee'] == c_row['Annee'])
        ]
        nb = len(inscrits_df)
        if nb > 0:
            groups, display_labels = {}, {}
            for _, r in inscrits_df.iterrows():
                nom_m = str(r.get('Nom_Membre', '')).strip()
                if not nom_m:
                    continue
                raw_dist = str(r.get('Distance', '')).strip()
                if not raw_dist or raw_dist.lower() in ['0', '0.0', 'nan', 'none']:
                    k_d, l_d = "non précisé", "Non précisé"
                elif raw_dist.lower() == 'x':
                    k_d, l_d = "x", "x"
                else:
                    k_d, l_d = raw_dist.lower(), raw_dist
                groups.setdefault(k_d, []).append(nom_m)
                display_labels[k_d] = l_d

            sorted_keys = sorted(groups.keys(), key=lambda k: (k in ['x', 'non précisé'], k))
            part_html = "".join(
                f"<div style='margin-bottom:3px;'>• <b>{html.escape(display_labels[k])}</b> : {', '.join(html.escape(n) for n in groups[k])}</div>"
                for k in sorted_keys
            )
            days_diff = int((c_row['Date_dt'].date() - today_date).days)
            lbl_enc = urllib.parse.quote(str(c_row['Label_Unique']))
            agenda_rows.append({
                "Date_obj": c_row['Date_dt'].date(),
                "Date_str": c_row['Date_dt'].strftime("%d/%m/%Y"),
                "Echeance_j": days_diff,
                "Nom de la course": str(c_row['Nom de la course']),
                "Lieu": str(c_row['Lieu']),
                "Discipline": str(c_row['Catégorie']),
                "Inscrits RD": nb,
                "Participants_HTML": part_html,
                "Action_URL": f"?course={lbl_enc}",
                "Label_Unique": str(c_row['Label_Unique'])
            })

    if not agenda_rows:
        st.info("Aucune course à venir avec des membres annoncés pour le moment. Utilise l'onglet **Courses** !")
    else:
        df_agenda = pd.DataFrame(agenda_rows).sort_values(by=["Date_obj", "Nom de la course"]).reset_index(drop=True)
        table_html = """
        <table class="rd-table">
            <thead>
                <tr>
                    <th>Date</th>
                    <th>Échéance</th>
                    <th>Course &amp; Lieu</th>
                    <th>Discipline</th>
                    <th style="text-align:center;">Inscrits</th>
                    <th>Participants par distance</th>
                    <th style="text-align:center;">Suivi club</th>
                </tr>
            </thead>
            <tbody>
        """
        for _, row_ag in df_agenda.iterrows():
            j_val = int(row_ag['Echeance_j'])
            if j_val == 0:
                b_txt, b_cls = "🔥 Aujourd'hui", "badge-j badge-urgent"
            elif j_val == 1:
                b_txt, b_cls = "⚡ Demain", "badge-j badge-urgent"
            elif j_val <= 7:
                b_txt, b_cls = f"Dans {j_val} j", "badge-j badge-urgent"
            else:
                b_txt, b_cls = f"Dans {j_val} j", "badge-j"

            table_html += f"""
                <tr>
                    <td data-label="Date" style="white-space:nowrap; font-weight:600;">{row_ag['Date_str']}</td>
                    <td data-label="Échéance"><span class="{b_cls}">{b_txt}</span></td>
                    <td data-label="Course">
                        <div style="font-weight:700; color:#0f172a;">{html.escape(row_ag['Nom de la course'])}</div>
                        <div style="font-size:12px; color:#64748b; margin-top:2px;">📍 {html.escape(row_ag['Lieu'])}</div>
                    </td>
                    <td data-label="Discipline" style="font-size:13px; color:#475569; white-space:nowrap;">{html.escape(row_ag['Discipline'])}</td>
                    <td data-label="Inscrits" style="text-align:center;"><span class="badge-count">{row_ag['Inscrits RD']}</span></td>
                    <td data-label="Participants" style="line-height:1.45; min-width:250px;">{row_ag['Participants_HTML']}</td>
                    <td data-label="Action" style="text-align:center;"><a class="btn-jyvais" href="{row_ag['Action_URL']}" target="_self">🙋‍♂️ J'y vais</a></td>
                </tr>
            """
        table_html += "</tbody></table>"
        st.markdown("\n".join(l.strip() for l in table_html.splitlines() if l.strip()), unsafe_allow_html=True)

# ==============================================================================
# TAB 2 : DERNIERS RÉSULTATS (DU PLUS RÉCENT AU PLUS ANCIEN + SAISIE RAPIDE)
# ==============================================================================
with tab_resultats:
    st.subheader(f"🏅 Derniers résultats ({titre_annees})")

    today_date_res = datetime.now().date()
    df_res_base = df_participations[
        (df_participations['Date_dt'].notna()) &
        (df_participations['Date_dt'].dt.date <= today_date_res)
    ].copy()

    if df_res_base.empty:
        st.info("Aucune course passée avec des membres enregistrés sur cette sélection.")
    else:
        col_rf1, col_rf2 = st.columns([1.4, 1.6])
        with col_rf1:
            filtre_res_only = st.checkbox("🏆 Uniquement avec un résultat saisi", value=False, key="chk_only_res")
        with col_rf2:
            membres_res = ["Tous les membres"] + sorted(df_res_base['Nom_Membre'].dropna().unique().tolist(), key=strip_accents)
            filtre_membre_res = st.selectbox("👤 Filtrer par membre :", membres_res, key="sel_m_res")

        # Saisie rapide d'un résultat après la course
        with st.expander("✍️ Ajouter / mettre à jour mon résultat après une course"):
            courses_res_dispo = sorted(
                df_res_base['Nom_Course'].dropna().unique().tolist(),
                key=lambda x: x.lower()
            )
            with st.form("form_saisie_resultat"):
                c_sr1, c_sr2 = st.columns([1.5, 1])
                with c_sr1:
                    sr_course = st.selectbox("Course :", courses_res_dispo)
                with c_sr2:
                    sr_membre = st.selectbox("Membre :", liste_membres) if liste_membres else st.text_input("Prénom et Nom :")
                c_sr3, c_sr4 = st.columns([1, 1.5])
                with c_sr3:
                    sr_dist = st.text_input("Distance parcourue (ex : 18 km) :")
                with c_sr4:
                    sr_res = st.text_input("Classement / Chrono (ex : 42 / 210, 1h35) :")
                if st.form_submit_button("✅ Enregistrer mon résultat", width="stretch") and sr_membre:
                    inf_match = df_res_base[df_res_base['Nom_Course'] == sr_course].iloc[0]
                    append_participation({
                        "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"),
                        "Date": str(inf_match['Date']),
                        "Lieu": str(inf_match['Lieu']),
                        "Nom_Membre": str(sr_membre),
                        "Nom_Course": str(sr_course),
                        "Distance": str(sr_dist),
                        "Statut": "Finisher",
                        "Resultat": str(sr_res)
                    })
                    st.success(f"Bravo {sr_membre} ! Résultat enregistré pour **{sr_course}**.")
                    st.rerun()

        if filtre_res_only:
            df_res_base = df_res_base[df_res_base['Resultat'].astype(str).str.strip() != ""].copy()
        if filtre_membre_res != "Tous les membres":
            df_res_base = df_res_base[df_res_base['Nom_Membre'] == filtre_membre_res].copy()

        if df_res_base.empty:
            st.info("Aucun résultat ne correspond à ce filtre.")
        else:
            df_res_merged = df_res_base.merge(
                df_courses[['Course_Key', 'Annee', 'Catégorie', 'Lieu']].drop_duplicates(subset=['Course_Key', 'Annee']),
                on=['Course_Key', 'Annee'], how='left', suffixes=('', '_ref')
            )
            df_res_merged['Catégorie'] = df_res_merged['Catégorie'].fillna('AUTRE')
            df_res_merged = df_res_merged.sort_values(
                by=['Date_dt', 'Nom_Course', 'Km_Calc', 'Nom_Membre'],
                ascending=[False, True, False, True]
            )

            table_res_html = """
            <table class="rd-table" style="margin-top:8px;">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Course &amp; Lieu</th>
                        <th>Discipline</th>
                        <th>Résultats des Raids Dingues</th>
                    </tr>
                </thead>
                <tbody>
            """
            for (dt_val, nom_course, _), grp in df_res_merged.groupby(['Date_dt', 'Nom_Course', 'Annee'], sort=False):
                date_str = dt_val.strftime("%d/%m/%Y") if pd.notna(dt_val) else ""
                lieu_val = str(grp['Lieu'].iloc[0]).strip() or (str(grp['Lieu_ref'].iloc[0]).strip() if 'Lieu_ref' in grp.columns else "")
                disc_val = str(grp['Catégorie'].iloc[0]).strip()

                lignes_m = []
                for _, rm in grp.iterrows():
                    nom_esc = html.escape(str(rm['Nom_Membre']).strip())
                    d_raw = str(rm.get('Distance', '')).strip()
                    d_txt = f" ({html.escape(d_raw)})" if d_raw and d_raw.lower() not in ['x', '0', '0.0', 'nan', 'none'] else ""
                    r_raw = str(rm.get('Resultat', '')).strip()
                    st_raw = str(rm.get('Statut', '')).strip()
                    if r_raw:
                        cls_b = "badge-res badge-podium" if get_rank_number(r_raw) in [1, 2, 3] else "badge-res"
                        b_html = f'<span class="{cls_b}">{html.escape(format_resultat_avec_emoji(r_raw))}</span>'
                    else:
                        b_html = f'<span style="color:#64748b; font-size:12.5px;">({html.escape(st_raw)})</span>' if st_raw else ""
                    lignes_m.append(f"<div style='margin-bottom:4px;'>• <b>{nom_esc}</b>{d_txt} {b_html}</div>")

                table_res_html += f"""
                    <tr>
                        <td data-label="Date" style="white-space:nowrap; font-weight:600;">{date_str}</td>
                        <td data-label="Course">
                            <div style="font-weight:700; color:#0f172a;">{html.escape(str(nom_course))}</div>
                            <div style="font-size:12px; color:#64748b; margin-top:2px;">📍 {html.escape(lieu_val)}</div>
                        </td>
                        <td data-label="Discipline" style="font-size:13px; color:#475569; white-space:nowrap;">{html.escape(disc_val)}</td>
                        <td data-label="Résultats" style="line-height:1.45; min-width:260px;">{''.join(lignes_m)}</td>
                    </tr>
                """
            table_res_html += "</tbody></table>"
            st.markdown("\n".join(l.strip() for l in table_res_html.splitlines() if l.strip()), unsafe_allow_html=True)

# ==============================================================================
# TAB 3 : FICHE COURSE & PARTICIPATION (COURSES À VENIR PAR DÉFAUT)
# ==============================================================================
with tab_fiche:
    st.subheader(f"📋 Consulter une course & participer ({titre_annees})")

    courses_triees = df_courses.sort_values(by=['Date_dt', 'Nom de la course'], na_position='last').reset_index(drop=True)
    if courses_triees.empty:
        st.warning("Aucune course disponible pour cette sélection.")
    else:
        col_f0, col_f1, col_f2 = st.columns([1, 1, 1])
        with col_f0:
            afficher_passees = st.checkbox(
                "🕒 Inclure passées",
                value=False,
                key="chk_courses_passees_fiche"
            )

        today_fiche = pd.Timestamp(datetime.now().date())
        if not afficher_passees:
            courses_dispo = courses_triees[
                (courses_triees['Date_dt'].isna()) |
                (courses_triees['Date_dt'] >= today_fiche)
            ].copy()
        else:
            courses_dispo = courses_triees.copy()

        with col_f1:
            depts_list = ["Tous"] + sorted(courses_dispo['Dept_Code'].dropna().unique().tolist())
            filtre_dept = st.selectbox("📍 Département :", depts_list, key="f_dept_fiche")

        with col_f2:
            filtre_dist = st.selectbox(
                "📏 Distance souhaitée :",
                ["Toutes", "Moins de 15 km", "15 à 30 km", "Plus de 30 km"],
                key="f_dist_fiche"
            )

        courses_filtrees = courses_dispo if filtre_dept == "Tous" else courses_dispo[courses_dispo['Dept_Code'] == filtre_dept]

        # Filtrage par distance
        if filtre_dist != "Toutes":
            def match_dist(detail_val):
                ds = extract_distances_list(detail_val)
                if not ds:
                    return False
                if filtre_dist == "Moins de 15 km":
                    return any(d <= 15.0 for d in ds)
                elif filtre_dist == "15 à 30 km":
                    return any(15.0 < d <= 30.0 for d in ds)
                elif filtre_dist == "Plus de 30 km":
                    return any(d > 30.0 for d in ds)
                return True

            courses_filtrees = courses_filtrees[courses_filtrees['Détail'].apply(match_dist)].copy()

        liste_labels = courses_filtrees['Label_Unique'].tolist()

        if not liste_labels:
            st.warning("Aucune course ne correspond à ces critères.")
            selected_label = None
        else:
            # Petit récapitulatif visuel quand un filtre est actif
            if filtre_dept != "Tous" or filtre_dist != "Toutes":
                with st.expander(f"📋 Voir les {len(liste_labels)} course(s) correspondante(s)", expanded=True):
                    st.dataframe(
                        courses_filtrees[['Date', 'Nom de la course', 'Lieu', 'Catégorie', 'Détail']],
                        hide_index=True,
                        width="stretch"
                    )

            def_idx = 0
            prev = st.session_state.get("sb_course_fiche", "")
            if prev in liste_labels:
                def_idx = liste_labels.index(prev)
            selected_label = st.selectbox("🔎 Ouvrir la fiche d'une course :", liste_labels, index=def_idx, key="sb_course_fiche")

        if selected_label:
            course_info = courses_filtrees[courses_filtrees['Label_Unique'] == selected_label].iloc[0]
            col_det1, col_det2 = st.columns([1.5, 1])

            with col_det1:
                st.markdown(f"### 🏁 {course_info['Nom de la course']}")
                st.markdown(f"**📅 Date :** {course_info['Date']}  |  **📍 Lieu :** {course_info['Lieu']}")
                st.markdown(f"**🏷️ Discipline :** {course_info['Catégorie']}  |  **📏 Détails :** {course_info['Détail'] if str(course_info['Détail']).strip() else 'Non précisé'}")

                date_inscr_val = str(course_info.get('Date inscription', '')).strip()
                if date_inscr_val and date_inscr_val.lower() not in ['nan', 'none', '0']:
                    st.markdown(f"**🗓️ Inscriptions :** {date_inscr_val}")

                url_c, statut_c = get_lien_info_row(course_info)
                c_btn1, c_btn2 = st.columns(2)
                with c_btn1:
                    if statut_c == "url":
                        st.link_button("🌐 Site / Inscription officielle", url_c, width="stretch")
                    elif statut_c == "complet":
                        st.error("🛑 COMPLET chez l'organisateur.")
                    elif statut_c == "clos":
                        st.warning("🔒 Inscriptions closes.")
                with c_btn2:
                    gcal_url = build_google_calendar_url(
                        course_info['Nom de la course'],
                        course_info['Date_dt'],
                        course_info['Lieu'],
                        course_info['Détail'],
                        url_c
                    )
                    if gcal_url:
                        st.link_button("📅 Ajouter à Google Agenda", gcal_url, width="stretch")

            with col_det2:
                img_src = get_event_image(course_info)
                if img_src:
                    try:
                        st.image(img_src, width="stretch")
                        with st.expander("🔍 Agrandir l'affiche"):
                            st.image(img_src, width="stretch")
                    except Exception:
                        st.caption("⚠️ Impossible de charger l'affiche.")

            st.divider()
            inscrits_course = df_participations_all[
                (df_participations_all['Course_Key'] == course_info['Course_Key']) &
                (df_participations_all['Annee'] == course_info['Annee'])
            ].copy()

            st.markdown(f"#### 👥 Membres Raids Dingues annoncés ({len(inscrits_course)})")
            if inscrits_course.empty:
                st.info("Aucun membre annoncé sur cette course pour le moment.")
            else:
                st.dataframe(inscrits_course[['Nom_Membre', 'Distance', 'Statut', 'Resultat']], hide_index=True, width="stretch")

            st.markdown("#### 🙋‍♂️ J'y vais ! (Ajouter ma participation)")
            with st.form("form_participation_fiche", clear_on_submit=True):
                col_p1, col_p2, col_p3 = st.columns([1.5, 1, 1])
                with col_p1:
                    membre_p = st.selectbox("Membre :", liste_membres) if liste_membres else st.text_input("Prénom et Nom :")
                with col_p2:
                    dist_p = st.text_input("Distance (ex : 15 km) :", value="x")
                with col_p3:
                    statut_p = st.selectbox("Statut :", ["Inscrit", "Intéressé", "Finisher", "Bénévole"])
                res_p = st.text_input("Résultat / Chrono (optionnel) :")
                if st.form_submit_button("✅ Enregistrer ma participation", width="stretch") and membre_p:
                    append_participation({
                        "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"),
                        "Date": str(course_info['Date']),
                        "Lieu": str(course_info['Lieu']),
                        "Nom_Membre": str(membre_p),
                        "Nom_Course": str(course_info['Nom de la course']),
                        "Distance": str(dist_p),
                        "Statut": str(statut_p),
                        "Resultat": str(res_p)
                    })
                    st.success(f"Participation enregistrée pour **{membre_p}** !")
                    st.rerun()

# ==============================================================================
# TAB 4 : CALENDRIER MENSUEL
# ==============================================================================
with tab_cal:
    st.subheader(f"📅 Calendrier Mensuel ({titre_annees})")

    annees_cal_dispo = sorted(df_courses['Annee'].dropna().unique().tolist())
    mois_noms = [f"{i:02d} - {MOIS_FR[i]}" for i in range(1, 13)]

    col_c0, col_c1, col_c2 = st.columns([1, 1.2, 1.5])
    with col_c0:
        default_y_idx = annees_cal_dispo.index(str(datetime.now().year)) if str(datetime.now().year) in annees_cal_dispo else 0
        annee_cal = st.selectbox("Année :", annees_cal_dispo, index=default_y_idx, key="sel_annee_cal")
    with col_c1:
        mois_choisi = st.selectbox("Mois :", mois_noms, index=datetime.now().month - 1, key="sel_mois_cal")
    with col_c2:
        type_cal = st.selectbox("Discipline :", ["Toutes"] + sorted(df_courses['Catégorie'].unique().tolist()), key="sel_type_cal")

    num_mois = int(mois_choisi.split(" - ")[0])
    df_cal = df_courses[
        (df_courses['Date_dt'].dt.year == int(annee_cal)) &
        (df_courses['Date_dt'].dt.month == num_mois)
    ].copy()

    if type_cal != "Toutes":
        df_cal = df_cal[df_cal['Catégorie'] == type_cal]
    df_cal = df_cal.sort_values(by=['Date_dt', 'Nom de la course'])

    if df_cal.empty:
        st.info(f"Aucune course répertoriée pour {MOIS_FR[num_mois]} {annee_cal} avec ce filtre.")
    else:
        cal_display = []
        for _, r in df_cal.iterrows():
            nb_ins = len(df_participations_all[
                (df_participations_all['Course_Key'] == r['Course_Key']) &
                (df_participations_all['Annee'] == r['Annee'])
            ])
            cal_display.append({
                "Date": r['Date_dt'].strftime("%d/%m/%Y") if pd.notna(r['Date_dt']) else r['Date'],
                "Course": r['Nom de la course'],
                "Lieu": r['Lieu'],
                "Discipline": r['Catégorie'],
                "Détails": r['Détail'],
                "Inscrits RD": nb_ins
            })
        st.dataframe(pd.DataFrame(cal_display), hide_index=True, width="stretch")

# ==============================================================================
# TAB 5 : CARTE INTERACTIVE DES COURSES & PANNEAU DROIT
# ==============================================================================
with tab_carte:
    st.subheader("🗺️ Localisation des courses & Détails")

    col_c1, col_c2, col_c3 = st.columns([2, 2, 2])
    with col_c1:
        cat_choices = ["Toutes les courses"] + sorted(df_courses['Catégorie'].unique().tolist())
        filtre_type = st.selectbox("🎯 Filtrer par discipline :", cat_choices, key="map_filtre_type")

    dates_valides = df_courses['Date_dt'].dropna()
    min_d = dates_valides.min().date() if not dates_valides.empty else date(2026, 1, 1)
    max_d = dates_valides.max().date() if not dates_valides.empty else date(2027, 12, 31)

    with col_c2:
        plage_dates = st.date_input("🗓️ Plage de dates :", value=(min_d, max_d), min_value=min_d, max_value=max_d, key="map_plage_dates")

    with col_c3:
        st.write("")
        filtre_inscrits = st.checkbox("🚩 Courses avec Raids Dingues uniquement", value=False, key="map_filtre_rd")

    if isinstance(plage_dates, (tuple, list)) and len(plage_dates) == 2:
        start_date, end_date = plage_dates[0], plage_dates[1]
    elif isinstance(plage_dates, (tuple, list)) and len(plage_dates) == 1:
        start_date = end_date = plage_dates[0]
    else:
        start_date, end_date = min_d, max_d

    col_map, col_details = st.columns([2, 1])
    diagnostic_gps = []

    with col_map:
        m = folium.Map(location=[46.67, -1.42], zoom_start=7, tiles="OpenStreetMap")
        for _, row in df_courses.iterrows():
            if filtre_type != "Toutes les courses" and row['Catégorie'] != filtre_type:
                continue
            if pd.isna(row['Date_dt']):
                continue
            course_d = row['Date_dt'].date()
            if not (start_date <= course_d <= end_date):
                continue

            nom_c = str(row['Nom de la course'])
            c_key = str(row['Course_Key'])
            inscrits_df = df_participations[
                (df_participations['Course_Key'] == c_key) &
                (df_participations['Annee'] == row['Annee'])
            ]
            nb_inscrits = len(inscrits_df)
            if filtre_inscrits and nb_inscrits == 0:
                continue

            lat, lon, source_geo = get_coords_expert(row['Lieu'], row=row)
            diagnostic_gps.append({
                "Course": row['Label_Unique'],
                "Lieu saisi": row['Lieu'],
                "Statut GPS": source_geo,
                "Latitude": round(lat, 4) if lat else None,
                "Longitude": round(lon, 4) if lon else None
            })

            if lat and lon:
                rng = random.Random(str(row['Label_Unique']))
                lat += rng.uniform(-0.004, 0.004)
                lon += rng.uniform(-0.004, 0.004)

                icon_color = "red" if nb_inscrits > 0 else "blue"
                icon_name, icon_prefix = get_icon_details(row['Catégorie'])
                popup_html = (
                    f"<div style='font-family:sans-serif; width:180px;'>"
                    f"<b>{html.escape(nom_c)}</b><br>"
                    f"📅 {row['Date']}<br>📍 {row['Lieu']}<br>"
                    f"🏃 {row['Catégorie']}<br><small>{row['Détail']}</small><br>"
                    f"<b>👥 Inscrits : {nb_inscrits}</b></div>"
                )
                folium.Marker(
                    location=[lat, lon],
                    popup=folium.Popup(popup_html, max_width=220),
                    tooltip=f"{row['Label_Unique']} ({row['Date']})",
                    name=str(row['Label_Unique']),
                    icon=folium.Icon(color=icon_color, icon=icon_name, prefix=icon_prefix)
                ).add_to(m)

        map_data = st_folium(m, width="100%", height=580, key="map_courses_v8", returned_objects=["last_object_clicked_tooltip"])

    with col_details:
        st.write("### 📜 Palmarès de la course")
        course_cliquee_label = None
        if map_data and map_data.get("last_object_clicked_tooltip"):
            course_cliquee_label = map_data["last_object_clicked_tooltip"].rsplit(" (", 1)[0].strip()

        if not course_cliquee_label:
            st.info("👈 Clique sur un marqueur de la carte pour afficher la liste des participants.")
        else:
            infos_matches = df_courses[df_courses["Label_Unique"] == course_cliquee_label]
            if infos_matches.empty:
                c_nom_clean = course_cliquee_label.rsplit(" (", 1)[0].strip()
                infos_matches = df_courses[df_courses["Nom de la course"] == c_nom_clean]

            if not infos_matches.empty:
                infos_selected = infos_matches.iloc[0]
                st.markdown(f"**Événement :** {infos_selected['Label_Unique']}")
                c_key = normalize_course_key(infos_selected['Nom de la course'])
                inscrits_course = df_participations[
                    (df_participations["Course_Key"] == c_key) &
                    (df_participations["Annee"] == infos_selected["Annee"])
                ]
                if inscrits_course.empty:
                    st.warning("Aucun Raid Dingue n'est encore annoncé pour cette course.")
                    st.write(f"🔗 [🙋‍♂️ J'y vais : {infos_selected['Nom de la course']}](?course={urllib.parse.quote(str(infos_selected['Label_Unique']))})")
                else:
                    st.success(f"👥 {len(inscrits_course)} participant(s)")
                    inscrits_course = inscrits_course.sort_values(by="Km_Calc", ascending=False)
                    disp_cols_c = [c for c in ["Nom_Membre", "Distance", "Resultat"] if c in inscrits_course.columns]
                    st.dataframe(inscrits_course[disp_cols_c].astype(str), hide_index=True, width="stretch")

    if diagnostic_gps:
        df_diag = pd.DataFrame(diagnostic_gps)
        non_places = df_diag[df_diag["Latitude"].isna()]
        with st.expander(f"🛠️ Contrôle GPS des courses ({len(df_diag) - len(non_places)}/{len(df_diag)} placées sur la carte)", expanded=False):
            if not non_places.empty:
                st.warning(f"⚠️ **{len(non_places)} course(s)** n'ont pas pu être placées (ex : lieu marqué `??` ou ville introuvable).")
            st.caption("💡 Astuce : pour forcer la position exacte d'un départ, ajoute une colonne **GPS** dans Google Sheets (ex : `46.6705, -1.4265`).")
            st.dataframe(df_diag, hide_index=True, width="stretch")

# ==============================================================================
# TAB 6 : FICHE MEMBRE (AVEC PHOTO + BADGES CLUB)
# ==============================================================================
with tab_membre:
    st.subheader("👤 Fiche Individuelle Membre")
    membres_actifs = sorted(
        df_participations_all['Nom_Membre'].dropna().astype(str).str.strip().unique().tolist(),
        key=strip_accents
    )
    membres_actifs = [m for m in membres_actifs if m and m.lower() != 'nan']

    if not membres_actifs:
        st.info("Aucune participation enregistrée pour le moment.")
    else:
        col_sel, col_pic = st.columns([2, 1.2])

        with col_sel:
            membre_sel = st.selectbox("Sélectionne un coureur :", membres_actifs, key="sel_membre_fiche")

            df_m_courses = df_participations_all[df_participations_all['Nom_Membre'] == membre_sel].copy()
            df_m_courses = df_m_courses.merge(df_c_meta, on=['Course_Key', 'Annee'], how='left')
            df_m_courses = df_m_courses.sort_values(by='Date_dt', ascending=False, na_position='last')

            col_mb1, col_mb2, col_mb3 = st.columns(3)
            with col_mb1:
                st.metric("🏁 Courses engagées", len(df_m_courses))
            with col_mb2:
                st.metric("📏 Km cumulés", f"{df_m_courses['Km_Calc'].sum():.1f} km")
            with col_mb3:
                st.metric("🏆 Podiums (Top 3)", sum(1 for v in df_m_courses['Resultat'] if get_rank_number(v) in [1, 2, 3]))

            badges = get_member_badges(df_m_courses, df_c_meta)
            if badges:
                st.markdown(
                    "".join(f'<span class="club-badge">{html.escape(b)}</span>' for b in badges),
                    unsafe_allow_html=True
                )

        # Recherche et affichage de la photo du membre à droite
        with col_pic:
            photo_path = None
            m_clean = strip_accents(membre_sel)
            prenom_seul = m_clean.split()[-1] if len(m_clean.split()) > 1 else m_clean
            nom_seul = m_clean.split()[0] if len(m_clean.split()) > 1 else m_clean

            fichiers_candidats = (
                glob.glob("photos/*.png") + glob.glob("photos/*.jpg") + glob.glob("photos/*.jpeg") +
                glob.glob("*.png") + glob.glob("*.jpg") + glob.glob("*.jpeg")
            )
            for f in fichiers_candidats:
                f_clean = strip_accents(os.path.basename(f))
                if m_clean in f_clean or (len(prenom_seul) > 2 and prenom_seul in f_clean) or (len(nom_seul) > 2 and nom_seul in f_clean):
                    photo_path = f
                    break

            if photo_path:
                st.image(photo_path, width=280)

        df_m_disp = df_m_courses.copy()
        df_m_disp['Resultat'] = df_m_disp['Resultat'].apply(format_resultat_avec_emoji)
        st.dataframe(
            df_m_disp[['Date', 'Nom_Course', 'Lieu', 'Distance', 'Statut', 'Resultat']],
            hide_index=True,
            width="stretch"
        )

# ==============================================================================
# TAB 7 : CLASSEMENT KILOMÉTRIQUE (FINISHERS UNIQUEMENT + SÉLECTEUR SAISON)
# ==============================================================================
with tab_classement:
    col_km_title, col_km_saison, col_km_metric = st.columns([2, 1.5, 1])

    with col_km_saison:
        choix_saison_km = st.radio(
            "Saison :",
            ["Toutes (2026 & 2027)", "2026", "2027"],
            horizontal=True,
            key="radio_saison_km"
        )

    if choix_saison_km == "2026":
        df_km_base = df_participations_all[df_participations_all['Annee'] == '2026'].copy()
        titre_km = "2026"
    elif choix_saison_km == "2027":
        df_km_base = df_participations_all[df_participations_all['Annee'] == '2027'].copy()
        titre_km = "2027"
    else:
        df_km_base = df_participations_all.copy()
        titre_km = "2026 & 2027"

    # Filtre strict : uniquement les kilomètres réellement parcourus
    mots_valides = ['terminé', 'termine', 'finisher']
    df_finishers = df_km_base[
        df_km_base['Statut'].astype(str).str.strip().str.lower().isin(mots_valides)
    ].copy()

    total_km_club = df_finishers['Km_Calc'].sum() if not df_finishers.empty else 0.0

    with col_km_title:
        st.subheader(f"🏆 Classement Kilométrique ({titre_km})")
    with col_km_metric:
        st.metric("Total club (Finishers)", f"{total_km_club:.1f} km")

    if df_finishers.empty:
        st.info("Aucun membre n'a encore le statut 'Terminé' ou 'Finisher' sur cette saison. Les kilomètres ne sont pas encore comptabilisés.")
    else:
        df_rank = df_finishers.groupby('Nom_Membre', as_index=False).agg(
            Courses=('Nom_Course', 'count'),
            Km_Total=('Km_Calc', 'sum')
        ).sort_values(by=['Km_Total', 'Courses'], ascending=[False, False]).reset_index(drop=True)

        # Récupération du sexe (H / F) depuis sexe_dict
        sexe_map = {'H': '👨 Homme', 'F': '👩 Femme'}
        df_rank['Sexe'] = df_rank['Nom_Membre'].apply(
            lambda m: sexe_map.get(sexe_dict.get(strip_accents(m), ''), '❓ Non renseigné')
        )

        podium = {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}
        df_rank.insert(0, 'Rang', [podium.get(i, str(i)) for i in range(1, len(df_rank) + 1)])
        df_rank['Km_Total'] = df_rank['Km_Total'].round(1)

        df_rank_disp = df_rank[['Rang', 'Nom_Membre', 'Sexe', 'Courses', 'Km_Total']].rename(columns={
            'Nom_Membre': 'Membre',
            'Courses': 'Nb Courses Terminées',
            'Km_Total': 'Distance Totale (km)'
        })

        def style_femmes(row):
            if 'Femme' in str(row['Sexe']):
                return ['background-color: #fef9c3; color: #1e293b; font-weight: 500;'] * len(row)
            return [''] * len(row)

        st.dataframe(
            df_rank_disp.style.apply(style_femmes, axis=1).format({'Distance Totale (km)': '{:.1f} km'}),
            hide_index=True,
            width="stretch"
        )

# ==============================================================================
# TAB 8 : STATISTIQUES GLOBALES
# ==============================================================================
with tab_stats_glob:
    st.subheader(f"📊 Statistiques à date ({titre_annees})")
    if df_merged_kpi.empty:
        st.info("Aucune donnée à date.")
    else:
        col_s_left, col_s_right = st.columns(2)
        with col_s_left:
            df_ev = df_merged_kpi.drop_duplicates(subset=['Course_Key', 'Annee', 'Date']).copy()
            df_ev['Mois_Num'] = df_ev['Date_dt'].dt.month
            df_mois_cnt = df_ev.groupby('Mois_Num', as_index=False).size()
            df_mois_cnt.columns = ['Mois_Num', 'Nombre de manifestations']
            df_mois_cnt['Mois'] = df_mois_cnt['Mois_Num'].map(MOIS_FR)
            st.write("#### 📅 Manifestations par mois")
            st.dataframe(df_mois_cnt.sort_values('Mois_Num')[['Mois', 'Nombre de manifestations']], hide_index=True, width="stretch")

            df_depts = df_ev['Dept_Code'].dropna().value_counts().reset_index()
            df_depts.columns = ['Code_Dept', 'Nombre de courses']
            df_depts['Lieu des courses'] = df_depts['Code_Dept'].apply(lambda c: f"{c} - {DEPTS_NAMES.get(c, 'Inconnu')}")
            st.write("#### 🗺️ Départements visités")
            st.dataframe(df_depts.sort_values('Code_Dept')[['Lieu des courses', 'Nombre de courses']], hide_index=True, width="stretch")

        with col_s_right:
            df_manif = df_merged_kpi.groupby('Nom_Course', as_index=False).agg(
                Participants=('Nom_Membre', 'count'),
                Km_Totaux=('Km_Calc', 'sum')
            ).sort_values(by=['Participants', 'Km_Totaux'], ascending=[False, False])
            df_manif['Km_Totaux'] = df_manif['Km_Totaux'].apply(lambda x: f"{x:.1f} km")
            st.write("#### 👥 Participants & Km par course")
            st.dataframe(df_manif, hide_index=True, width="stretch")

            st.write("#### 🗺️ Carte des départements visités")
            if not df_depts.empty:
                try:
                    geojson_d = load_geojson_depts()
                    m_depts = folium.Map(location=[46.5, 2.0], zoom_start=5, tiles="OpenStreetMap")
                    depts_visites = set(df_depts['Code_Dept'].dropna().astype(str).str.zfill(2).tolist())

                    def style_depts(feature):
                        code_prop = str(feature['properties'].get('code', feature['properties'].get('code_dept', ''))).strip().zfill(2)
                        if code_prop in depts_visites:
                            return {
                                'fillColor': '#2563eb',
                                'color': '#1d4ed8',
                                'weight': 1.5,
                                'fillOpacity': 0.65
                            }
                        return {
                            'fillColor': '#f1f5f9',
                            'color': '#cbd5e1',
                            'weight': 0.5,
                            'fillOpacity': 0.2
                        }

                    folium.GeoJson(
                        geojson_d,
                        style_function=style_depts,
                        tooltip=folium.GeoJsonTooltip(fields=['code', 'nom'], aliases=['Dept:', 'Nom:'])
                    ).add_to(m_depts)

                    st_folium(m_depts, width="100%", height=380, key="map_depts_visited_v6")
                except Exception as e:
                    st.warning(f"Erreur d'affichage de la carte : {e}")
            else:
                st.info("Aucun département visité à date sur cette sélection.")
                
# ==============================================================================
# TAB 9 : PROPOSER UNE COURSE (ÉCRITURE SÉCURISÉE DANS L'ONGLET PROPOSITIONS)
# ==============================================================================
with tab_ajout:
    st.subheader("➕ Proposer une course au calendrier")
    st.caption(
        "Une course manque au programme ? Propose-la ici ! "
        "Elle sera ajoutée à la file d'attente du bureau pour validation (sans toucher aux onglets 2026/2027)."
    )

    with st.form("form_proposition_course", clear_on_submit=True):
        col_a1, col_a2 = st.columns([1.5, 1])
        with col_a1:
            prop_nom = st.text_input("Nom de la course * (ex : Trail des Loups)")
        with col_a2:
            prop_date = st.date_input("Date *", format="DD/MM/YYYY")

        col_a3, col_a4 = st.columns([1.5, 1])
        with col_a3:
            prop_lieu = st.text_input("Ville et département * (ex : CHANTONNAY (85))")
        with col_a4:
            prop_type = st.selectbox(
                "Type *",
                ["TRAIL", "COURSE NATURE", "COURSE SUR ROUTE", "COURSE D'ORIENTATION", "RAID NATURE", "TRIATHLON", "BACKYARD", "HYROX", "AUTRE"]
            )

        col_a5, col_a6 = st.columns([1.5, 1])
        with col_a5:
            prop_detail = st.text_input("Distances / Détails (ex : 10, 20 ou 35 km)")
        with col_a6:
            prop_auteur = st.selectbox("Proposée par :", liste_membres) if liste_membres else st.text_input("Ton prénom et nom :")

        prop_lien = st.text_input("Lien du site officiel ou Klikego / Chrono-Start (optionnel)")

        if st.form_submit_button("✅ Envoyer la proposition", width="stretch"):
            if not prop_nom.strip() or not prop_lieu.strip():
                st.error("⚠️ Merci de renseigner au minimum le **Nom** et le **Lieu** de la course.")
            else:
                new_prop = {
                    "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "Propose_Par": str(prop_auteur).strip(),
                    "Date": prop_date.strftime("%d/%m/%Y"),
                    "Nom_Course": prop_nom.strip(),
                    "Lieu": prop_lieu.strip().upper(),
                    "Type": prop_type,
                    "Details": prop_detail.strip(),
                    "Lien_Web": prop_lien.strip(),
                    "Statut": "À valider"
                }
                try:
                    cols_prop = ["Horodatage", "Propose_Par", "Date", "Nom_Course", "Lieu", "Type", "Details", "Lien_Web", "Statut"]
                    try:
                        df_prop_fresh = conn.read(worksheet="PROPOSITIONS", ttl=0)
                        if df_prop_fresh is None or df_prop_fresh.empty:
                            df_prop_fresh = pd.DataFrame(columns=cols_prop)
                    except Exception:
                        df_prop_fresh = pd.DataFrame(columns=cols_prop)

                    df_prop_upd = pd.concat([df_prop_fresh, pd.DataFrame([new_prop])], ignore_index=True)
                    conn.update(worksheet="PROPOSITIONS", data=df_prop_upd)
                    st.cache_data.clear()
                    st.success(f"🎉 Merci ! **{prop_nom.strip()}** ({prop_date.strftime('%d/%m/%Y')}) a bien été transmise au bureau.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erreur lors de l'enregistrement dans PROPOSITIONS : {e}")

    # Affichage des propositions déjà envoyées pour éviter les doublons
    st.divider()
    st.markdown("#### 📋 Propositions déjà en attente")
    try:
        df_props_view = conn.read(worksheet="PROPOSITIONS", ttl=60)
        if df_props_view is not None and not df_props_view.empty:
            df_props_view = df_props_view.dropna(how="all")
            disp_cols_p = [c for c in ["Date", "Nom_Course", "Lieu", "Type", "Details", "Propose_Par", "Statut"] if c in df_props_view.columns]
            st.dataframe(df_props_view[disp_cols_p].astype(str), hide_index=True, width="stretch")
        else:
            st.info("Aucune proposition en attente pour le moment.")
    except Exception:
        st.caption("ℹ️ Crée l'onglet `PROPOSITIONS` dans Google Sheets pour activer le suivi des propositions.")
        
# ==============================================================================
# 8. PIED DE PAGE : FRISE DES SPORTS
# ==============================================================================
frise_b64 = get_img_base64(["frise_sports.png", "frise_sports.jpg", "frise.png", "frise.jpg"])
if frise_b64:
    st.markdown(f"""
    <div style="background-color:#990d0d; border-radius:10px; padding:12px 16px; margin-top:20px; text-align:center;">
        <img src="{frise_b64}" style="max-width:100%; max-height:115px; object-fit:contain;" alt="Sports Raids Dingues 85"/>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #990d0d 0%, #7a0909 100%);
        color:#ffffff; border-radius:10px; padding:16px 12px; margin-top:20px;
        display:grid; grid-template-columns:repeat(auto-fit, minmax(120px, 1fr));
        gap:10px; text-align:center;
    ">
        <div><div style="font-size:28px;">🧭</div><div style="font-size:11.5px; font-weight:800;">COURSE D'ORIENTATION</div></div>
        <div><div style="font-size:28px;">🏃‍♂️</div><div style="font-size:11.5px; font-weight:800;">TRAIL</div></div>
        <div><div style="font-size:28px;">🚵‍♂️</div><div style="font-size:11.5px; font-weight:800;">VTT</div></div>
        <div><div style="font-size:28px;">🛶</div><div style="font-size:11.5px; font-weight:800;">RAID MULTISPORTS</div></div>
    </div>
    """, unsafe_allow_html=True)
