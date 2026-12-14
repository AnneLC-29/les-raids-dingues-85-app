import streamlit as st
import pandas as pd
from streamlit_gsheets import GSheetsConnection
from datetime import datetime, date
import calendar
import html
import urllib.parse
import folium
from streamlit_folium import st_folium
import streamlit.components.v1 as components
import re
import unicodedata
import os
import glob
import random
import requests
from geopy.geocoders import Nominatim
import base64

# Initialisation du géolocaliseur de secours
geolocator = Nominatim(user_agent="raids_dingues_app_85_v2")

# Compteur de visiteurs uniques (IP)
@st.cache_resource
def get_ip_tracker():
    return set()

ip_set = get_ip_tracker()
try:
    headers = st.context.headers
    ip_client = headers.get("X-Forwarded-For", "").split(",")[0].strip()
    if ip_client:
        ip_set.add(ip_client)
except Exception:
    pass

# Chargement sécurisé du GeoJSON des départements (API officielle État + miroirs)
@st.cache_data(ttl=3600)
def load_geojson_depts():
    urls = [
        "https://geo.api.gouv.fr/departements?format=geojson&geometry=contour",
        "https://cdn.jsdelivr.net/gh/gregoiredavid/france-geojson@master/departements-version-simplifiee.geojson",
        "https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson"
    ]
    req_headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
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

MOIS_TEXTE = {
    "janvier": 1, "janv": 1, "février": 2, "fevrier": 2, "févr": 2, "fevr": 2, "mars": 3,
    "avril": 4, "avr": 4, "mai": 5, "juin": 6, "juillet": 7, "juil": 7, "août": 8, "aout": 8,
    "septembre": 9, "sept": 9, "octobre": 10, "oct": 10, "novembre": 11, "nov": 11, "décembre": 12, "decembre": 12, "déc": 12, "dec": 12
}

def strip_accents(text):
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize('NFD', text)
    text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
    return text.strip().upper()

def format_nom_prenom(nom_str, prenom_str=None):
    """Formate en 'NOM Prénom' (NOM en majuscules, Prénom avec initiale majuscule même composé)."""
    def cap_prenom(p):
        return re.sub(r"([a-zA-ZÀ-ÿ]+)", lambda m: m.group(1).capitalize(), str(p).strip())

    if prenom_str is not None:
        nom_clean = str(nom_str).strip().upper()
        prenom_clean = cap_prenom(prenom_str)
        return f"{nom_clean} {prenom_clean}".strip()

    raw = re.sub(r'\s+', ' ', str(nom_str).strip())
    if not raw or raw.lower() in ["nan", "none"]:
        return ""
    parts = raw.split(' ')
    if len(parts) == 1:
        return parts[0].upper()
    nom_clean = " ".join(parts[:-1]).upper()
    prenom_clean = cap_prenom(parts[-1])
    return f"{nom_clean} {prenom_clean}"

def clean_course_key(text):
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize('NFD', text)
    text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-zA-Z0-9]', '', text).upper()

def normalize_lieu(lieu):
    if not lieu or pd.isna(lieu):
        return ""
    text = str(lieu).split('(')[0]
    text = text.replace('\xa0', ' ').replace('-', ' ').replace('/', ' ')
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
    ville_clean = re.sub(r'\b[Ss][Tt][Ee]\b\.?', 'Sainte', ville_clean)
    ville_clean = ville_clean.replace('/', ' sur ')
    ville_clean = re.sub(r'\s+', ' ', ville_clean).strip()
    
    if code in PAYS_CODES:
        return ville_clean, None, PAYS_CODES[code]
    
    if code and re.match(r'^(\d{1,3}|2A|2B)$', code):
        dept_fmt = code.zfill(2) if code.isdigit() and len(code) == 1 else code
        return ville_clean, dept_fmt, "France"
        
    return ville_clean, None, "France"

def extract_dept(lieu_str):
    if pd.isna(lieu_str):
        return None
    _, dept, pays = parse_lieu_details(lieu_str)
    return dept if pays == "France" else None

def parse_gps_override(row):
    if row is None:
        return None, None
    for col in row.index:
        col_low = str(col).strip().lower()
        if col_low in ["gps", "coordonnees", "coordonnées", "lat_lon", "latlon"]:
            val = str(row[col]).strip()
            if val and val.lower() not in ["nan", "none", ""]:
                nums = re.findall(r'-?\d+\.\d+', val.replace(',', '.'))
                if len(nums) >= 2:
                    lat, lon = float(nums[0]), float(nums[1])
                    if -90 <= lat <= 90 and -180 <= lon <= 180:
                        return lat, lon
    return None, None

def parse_course_date(d_str):
    if pd.isna(d_str):
        return pd.NaT
    d_str = str(d_str).strip().lower()
    
    match_chiffres = re.findall(r'(\d{1,2})/(\d{1,2})/(\d{2,4})', d_str)
    if match_chiffres:
        day, month, year = match_chiffres[-1]
        year_int = int(year) + 2000 if len(year) == 2 else int(year)
        try:
            return pd.Timestamp(year=year_int, month=int(month), day=int(day))
        except Exception:
            pass
            
    for m_nom, m_num in MOIS_TEXTE.items():
        if m_nom in d_str:
            jours = re.findall(r'\b\d{1,2}\b', d_str)
            annees = re.findall(r'\b20\d{2}\b', d_str)
            if jours:
                day_val = int(jours[-1])
                year_val = int(annees[0]) if annees else 2026
                try:
                    return pd.Timestamp(year=year_val, month=m_num, day=day_val)
                except Exception:
                    pass
    return pd.NaT

def clean_season_year(d_str, date_dt, default_year=2026):
    if pd.notna(date_dt) and date_dt.year in [2026, 2027]:
        return int(date_dt.year)
    match = re.search(r'\b(202[67])\b', str(d_str))
    if match:
        return int(match.group(1))
    return int(default_year)

def get_rank_number(res_str):
    if pd.isna(res_str) or not str(res_str).strip():
        return None
    match = re.search(r'^\s*(\d+)', str(res_str).strip())
    return int(match.group(1)) if match else None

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
    lien_web = ""
    for col in row.index:
        if "lien" in str(col).lower() and "web" in str(col).lower():
            lien_web = str(row[col]).strip()
            break
    lien_std = str(row.get('Lien', '')).strip()
    
    for val in [lien_std, lien_web]:
        if "complet" in val.lower() or "clos" in val.lower():
            return None, "complet"
            
    for val in [lien_web, lien_std]:
        if not val or val.lower() in ["nan", "none", ""]:
            continue
        match = re.search(r'https?://[^\s\)\(\"\']+', val)
        if match:
            return match.group(0), "url"
        match_www = re.search(r'www\.[^\s\)\(\"\']+', val)
        if match_www:
            return "https://" + match_www.group(0), "url"
            
    if "lien" in lien_std.lower() or "inscription" in lien_std.lower():
        return None, "texte_seul"
    return None, "empty"

def get_event_image(row):
    for col in row.index:
        col_low = str(col).strip().lower()
        if any(mot in col_low for mot in ["affiche", "visuel", "image", "photo"]):
            raw_val = str(row[col]).strip()
            if raw_val and raw_val.lower() not in ["nan", "none", ""]:
                match_url = re.search(r'https?://[^\s\)\(\"\']+', raw_val)
                url_found = match_url.group(0) if match_url else None
                if not url_found:
                    match_www = re.search(r'www\.[^\s\)\(\"\']+', raw_val)
                    if match_www:
                        url_found = "https://" + match_www.group(0)
                if url_found:
                    return format_gdrive_url(url_found)
    
    c_clean = strip_accents(str(row.get("Nom de la course", "")))
    if len(c_clean) > 3:
        candidats = (
            glob.glob("affiches/*.png") + glob.glob("affiches/*.jpg") + glob.glob("affiches/*.jpeg") +
            glob.glob("visuels/*.png") + glob.glob("visuels/*.jpg") + glob.glob("visuels/*.jpeg")
        )
        for f in candidats:
            f_clean = strip_accents(os.path.basename(f))
            if c_clean in f_clean:
                return f
    return None

# 1. Configuration de la page (sidebar fermée par défaut pour mobile)
st.set_page_config(
    page_title="Raids Dingues 85",
    page_icon="🏃‍♂️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- CSS RESPONSIVE GLOBAL (ORDINATEUR + SMARTPHONE) ---
st.markdown("""
<style>
    /* Ajustement des marges globales */
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 1.5rem !important;
    }

    /* En-tête club responsive */
    .rd-banner {
        background: linear-gradient(135deg, #990d0d 0%, #7a0909 100%);
        color: #ffffff;
        padding: 20px 28px;
        border-radius: 10px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 14px;
        box-shadow: 0 4px 12px rgba(153, 13, 13, 0.22);
    }
    .rd-banner-title {
        font-size: 32px;
        font-weight: 900;
        letter-spacing: 1.5px;
        line-height: 1.1;
        text-transform: uppercase;
    }
    .rd-banner-sub {
        font-size: 15px;
        font-weight: 500;
        margin-top: 6px;
        color: #f8fafc;
    }
    .rd-banner-desc {
        font-size: 13px;
        margin-top: 3px;
        color: #fecaca;
    }
    .rd-banner-logo img {
        max-height: 115px;
        width: auto;
        object-fit: contain;
    }

    /* Onglets confortables au pouce */
    button[data-baseweb="tab"] {
        font-size: 14px !important;
        font-weight: 600 !important;
        padding: 8px 14px !important;
    }

    /* Tableaux Agenda & Résultats (Version Desktop par défaut) */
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
        padding: 12px 14px;
        border-bottom: 2px solid #e2e8f0;
        white-space: nowrap;
    }
    .rd-table td {
        padding: 12px 14px;
        border-bottom: 1px solid #f1f5f9;
        vertical-align: top;
        color: #1e293b;
    }
    .rd-table tr:hover td {
        background-color: #f8fafc;
    }

    /* Badges & Boutons */
    .badge-j { display: inline-block; padding: 3px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; background-color: #eff6ff; color: #1d4ed8; white-space: nowrap; }
    .badge-urgent { background-color: #fef2f2; color: #dc2626; }
    .badge-count { display: inline-block; padding: 2px 9px; border-radius: 12px; font-weight: 700; font-size: 13px; background-color: #f1f5f9; color: #0f172a; }
    .btn-jyvais { display: inline-block; padding: 6px 12px; border-radius: 6px; background-color: #eff6ff; color: #1d4ed8 !important; text-decoration: none !important; font-weight: 600; font-size: 13px; white-space: nowrap; border: 1px solid #bfdbfe; }
    .btn-jyvais:hover { background-color: #dbeafe; }
    .badge-res { display: inline-block; padding: 2px 8px; border-radius: 6px; font-weight: 600; font-size: 12.5px; background-color: #f1f5f9; color: #0f172a; margin-left: 4px; }
    .badge-podium { background-color: #fef3c7; color: #92400e; border: 1px solid #fde68a; }

    /* ================== ADAPTATION SMARTPHONE (< 768px) ================== */
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-top: 0.75rem !important;
        }
        .rd-banner {
            padding: 14px 16px;
            margin-bottom: 10px;
            flex-wrap: nowrap;
        }
        .rd-banner-title {
            font-size: 20px;
            letter-spacing: 0.8px;
        }
        .rd-banner-sub {
            font-size: 13px;
            margin-top: 4px;
        }
        .rd-banner-desc {
            display: none;
        }
        .rd-banner-logo img {
            max-height: 62px;
        }

        /* Évite le zoom automatique iOS sur les champs texte/select */
        input, select, textarea {
            font-size: 16px !important;
        }
        button[data-baseweb="tab"] {
            font-size: 13px !important;
            padding: 6px 10px !important;
        }

        /* Transformation automatique des tableaux en CARTES VERTICALES sur mobile */
        .rd-table, .rd-table tbody, .rd-table tr, .rd-table td {
            display: block;
            width: 100%;
            box-sizing: border-box;
        }
        .rd-table thead {
            display: none;
        }
        .rd-table {
            background: transparent;
            box-shadow: none;
        }
        .rd-table tr {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            margin-bottom: 12px;
            padding: 12px 14px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        }
        .rd-table td {
            padding: 4px 0 !important;
            border-bottom: none !important;
            text-align: left !important;
            min-width: 0 !important;
        }
        .rd-table td[data-label="Date"] {
            display: inline-block;
            width: auto;
            font-size: 13px;
            color: #475569;
            margin-right: 8px;
        }
        .rd-table td[data-label="Échéance"] {
            display: inline-block;
            width: auto;
        }
        .rd-table td[data-label="Course"] {
            margin-top: 6px;
            font-size: 15px;
        }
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
        .rd-table td[data-label="Inscrits"] {
            display: inline-block;
            width: auto;
            margin-top: 4px;
        }
        .rd-table td[data-label="Inscrits"]::before {
            content: "👥 ";
            font-size: 12px;
        }
        .rd-table td[data-label="Participants"],
        .rd-table td[data-label="Résultats"] {
            margin-top: 8px;
            padding-top: 8px !important;
            border-top: 1px dashed #e2e8f0 !important;
            font-size: 13.5px;
        }
        .rd-table td[data-label="Action"] {
            margin-top: 10px;
        }
        .btn-jyvais {
            display: block;
            text-align: center;
            width: 100%;
            padding: 8px 12px;
            font-size: 14px;
        }
    }
</style>
""", unsafe_allow_html=True)

# 2. Connexion au Google Sheet
conn = st.connection("gsheets", type=GSheetsConnection)

def read_bdd_sheet(sheet_name, default_year):
    for h in [5, 0, 1, 4]:
        try:
            df = conn.read(worksheet=sheet_name, header=h, ttl=10)
            for c in df.columns:
                if "nom" in str(c).lower() and "course" in str(c).lower():
                    df = df.rename(columns={c: "Nom de la course"})
                    df["Source_Annee"] = default_year
                    return df
        except Exception:
            continue
    return pd.DataFrame()

df_2026 = read_bdd_sheet("BDD 2026", 2026)
df_2027 = read_bdd_sheet("BDD 2027", 2027)
if df_2027.empty:
    df_2027 = read_bdd_sheet("2027", 2027)

df_courses_raw = pd.concat([df_2026, df_2027], ignore_index=True)
df_participations_raw = conn.read(worksheet="PARTICIPATIONS", ttl=10)

# Sécurisation des types
for col in df_participations_raw.columns:
    df_participations_raw[col] = df_participations_raw[col].fillna("").astype(str)

for col in df_courses_raw.columns:
    df_courses_raw[col] = df_courses_raw[col].fillna("").astype(str)

# Correction automatique des colonnes PARTICIPATIONS
rename_cols = {}
for c in df_participations_raw.columns:
    if "sultat" in str(c).lower():
        rename_cols[c] = "Resultat"
    elif str(c).lower() in ["nom_prenom", "prenom_nom"]:
        rename_cols[c] = "Nom_Membre"
    elif str(c).lower() == "distance_choisie":
        rename_cols[c] = "Distance"

if rename_cols:
    df_participations_raw = df_participations_raw.rename(columns=rename_cols)

# Traitement strict des dates et années (Verrouillage 2026 / 2027)
df_courses_raw = df_courses_raw[df_courses_raw["Nom de la course"].str.strip() != ""].copy()
df_courses_raw['Date_dt'] = df_courses_raw['Date'].apply(parse_course_date)
df_courses_raw['Annee'] = df_courses_raw.apply(
    lambda r: clean_season_year(r['Date'], r['Date_dt'], r.get('Source_Annee', 2026)), axis=1
)
df_courses_raw = df_courses_raw[df_courses_raw['Annee'].isin([2026, 2027])].copy()

df_courses_raw['Course_Key'] = df_courses_raw['Nom de la course'].apply(clean_course_key)
df_courses_raw['Dept_Code'] = df_courses_raw['Lieu'].apply(extract_dept)
df_courses_raw['Label_Unique'] = df_courses_raw.apply(lambda r: f"{r['Nom de la course']} ({r['Annee']})", axis=1)

df_participations_raw['Date_dt'] = df_participations_raw['Date'].apply(parse_course_date)
df_participations_raw['Annee'] = df_participations_raw.apply(
    lambda r: clean_season_year(r['Date'], r['Date_dt'], 2026), axis=1
)
df_participations_raw = df_participations_raw[df_participations_raw['Annee'].isin([2026, 2027])].copy()
df_participations_raw['Course_Key'] = df_participations_raw['Nom_Course'].apply(clean_course_key)

def extraire_km(distance_str):
    if pd.isna(distance_str):
        return 0.0
    val = str(distance_str).replace(',', '.').lower().replace('km', '').strip()
    match = re.search(r"(\d+(\.\d+)?)", val)
    if match:
        return float(match.group(1))
    return 0.0

df_participations_raw['Km_Calc'] = df_participations_raw['Distance'].apply(extraire_km)

# ================= BARRE LATÉRALE (DISCRÈTE) =================
st.sidebar.title("📊 Statistiques")
st.sidebar.metric("🌐 Visiteurs uniques (IP)", len(ip_set))
st.sidebar.info("📱 **Astuce mobile :** sur Safari (iPhone) ou Chrome (Android), clique sur **Partager / Menu ⋮ → Sur l'écran d'accueil** pour installer l'appli sur ton téléphone !")

# ================= BANDEAU CLUB + SÉLECTEUR SAISON ACCESSIBLE SUR MOBILE =================
def get_img_base64(path_list):
    for p in path_list:
        if os.path.exists(p):
            with open(p, "rb") as f:
                ext = os.path.splitext(p)[1].lower().replace(".", "")
                mime = "jpeg" if ext in ["jpg", "jpeg"] else "png"
                return f"data:image/{mime};base64,{base64.b64encode(f.read()).decode()}"
    return None

logo_b64 = get_img_base64(["logo_rd85.png", "logo_rd85.jpg", "logo.png", "logo.jpg"])

logo_html = (
    f'<img src="{logo_b64}" alt="Logo Raids Dingues 85"/>'
    if logo_b64 else
    '<div style="font-size: 46px; line-height: 1; text-align: center;">🧭</div>'
)

# Sélecteur de saison directement visible sur PC et Smartphone
col_top_saison, col_top_tip = st.columns([2, 3])
with col_top_saison:
    choix_saison_ui = st.radio(
        "📅 Saison affichée :",
        ["Toutes (2026 & 2027)", "2026", "2027"],
        horizontal=True,
        label_visibility="collapsed"
    )

if choix_saison_ui == "2026":
    saisons_selectionnees = [2026]
elif choix_saison_ui == "2027":
    saisons_selectionnees = [2027]
else:
    saisons_selectionnees = [2026, 2027]

titre_annees = " & ".join(map(str, sorted(saisons_selectionnees)))

st.markdown(f"""
<div class="rd-banner">
    <div>
        <div class="rd-banner-title">LES RAIDS DINGUES 85</div>
        <div class="rd-banner-sub">Suivi des courses — Saison {titre_annees}</div>
        <div class="rd-banner-desc">Association Sport Nature dans le sud-Vendée • Calendrier, Carte &amp; Résultats</div>
    </div>
    <div class="rd-banner-logo">
        {logo_html}
    </div>
</div>
""", unsafe_allow_html=True)

# Filtrage global selon la ou les saisons sélectionnées
df_courses = df_courses_raw[df_courses_raw['Annee'].isin(saisons_selectionnees)].sort_values(by='Date_dt').copy()
df_participations = df_participations_raw[df_participations_raw['Annee'].isin(saisons_selectionnees)].copy()

# Lecture de l'onglet MEMBRES (formatage strict NOM Prénom + dédoublonnage)
df_membres_clean = pd.DataFrame()
membres_uniques = {}
try:
    df_membres = conn.read(worksheet="MEMBRES", ttl=10)
    if df_membres is not None and not df_membres.empty:
        col_nom_m = next((c for c in df_membres.columns if str(c).strip().upper() == "NOM"), df_membres.columns[0])
        col_prenom_m = next((c for c in df_membres.columns if "PRENOM" in strip_accents(str(c))), None)
        col_sexe_m = next((c for c in df_membres.columns if "SEXE" in strip_accents(str(c))), None)

        if col_prenom_m:
            df_membres['Nom_Complet'] = df_membres.apply(
                lambda r: format_nom_prenom(r[col_nom_m], r[col_prenom_m]), axis=1
            )
        else:
            df_membres['Nom_Complet'] = df_membres[col_nom_m].apply(format_nom_prenom)

        df_membres = df_membres[~df_membres['Nom_Complet'].str.lower().isin(["", "nan", "none"])].copy()
        df_membres['Key_Match'] = df_membres['Nom_Complet'].apply(strip_accents)

        if col_sexe_m:
            df_membres['Sexe_Clean'] = df_membres[col_sexe_m].fillna("").astype(str).str.strip().str.upper()
        else:
            df_membres['Sexe_Clean'] = ""

        df_membres_clean = df_membres[['Key_Match', 'Sexe_Clean']].drop_duplicates(subset=['Key_Match']).copy()

        for _, rm in df_membres.iterrows():
            k = rm['Key_Match']
            if k and k not in membres_uniques:
                membres_uniques[k] = rm['Nom_Complet']
except Exception:
    pass

# Complément + normalisation de l'affichage dans PARTICIPATIONS
if "Nom_Membre" in df_participations_raw.columns:
    for m_part in df_participations_raw["Nom_Membre"].dropna().astype(str).str.strip():
        m_fmt = format_nom_prenom(m_part)
        k = strip_accents(m_fmt)
        if k and k not in ["", "NAN", "NONE", "COURSE NON TROUVEE"] and k not in membres_uniques:
            membres_uniques[k] = m_fmt

    df_participations["Nom_Membre"] = df_participations["Nom_Membre"].apply(
        lambda x: membres_uniques.get(strip_accents(format_nom_prenom(x)), format_nom_prenom(x))
    )

liste_membres = sorted(membres_uniques.values(), key=lambda x: strip_accents(x))

MOIS_FR = {
    1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin",
    7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"
}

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
            resp = requests.get(
                "https://api-adresse.data.gouv.fr/search/",
                params=params,
                timeout=3
            )
            if resp.status_code == 200:
                features = resp.json().get("features", [])
                for feat in features:
                    props = feat.get("properties", {})
                    score = props.get("score", 0)
                    context = str(props.get("context", ""))
                    postcode = str(props.get("postcode", ""))
                    if score < 0.45:
                        continue
                    if dept:
                        if not (context.startswith(dept) or postcode.startswith(dept)):
                            continue
                    lon, lat = feat["geometry"]["coordinates"]
                    return lat, lon
        except Exception:
            pass
    return None, None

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
        lat, lon, src = runtime_geo_cache[cache_key]
        return lat, lon, src
    
    if pays == "France":
        lat, lon = query_ban_strict(ville_clean, dept)
        if lat and lon:
            runtime_geo_cache[cache_key] = (lat, lon, "🇫🇷 API État (vérifié)")
            return lat, lon, "🇫🇷 API État (vérifié)"
            
        if " - " in ville_clean:
            ville_principale = ville_clean.split(" - ")[0].strip()
            lat, lon = query_ban_strict(ville_principale, dept)
            if lat and lon:
                runtime_geo_cache[cache_key] = (lat, lon, "🇫🇷 API État (commune)")
                return lat, lon, "🇫🇷 API État (commune)"
    
    try:
        if pays == "France":
            dept_nom = DEPTS_NAMES.get(dept, "") if dept else ""
            query_osm = f"{ville_clean}, {dept_nom}, France" if dept_nom else f"{ville_clean}, France"
        else:
            query_osm = f"{ville_clean}, {pays}"
            
        loc = geolocator.geocode(query_osm, timeout=3)
        if loc:
            src_label = f"🌍 OpenStreetMap ({pays})"
            runtime_geo_cache[cache_key] = (loc.latitude, loc.longitude, src_label)
            return loc.latitude, loc.longitude, src_label
    except Exception:
        pass
        
    return None, None, f"❌ Introuvable ({ville_clean}, {pays})"

def categorize_course(type_course):
    t = str(type_course).upper()
    if "ORIENTATION" in t or "CO " in t or "CVO" in t or "RAID" in t:
        return "Orientation / Raid"
    elif "TRAIL" in t or "NATURE" in t or "BACKYARD" in t:
        return "Trail / Nature"
    elif "ROUTE" in t or "MARATHON" in t or "10 KM" in t or "SEMI" in t:
        return "Course sur route"
    elif "TRIATHLON" in t or "SWIMRUN" in t or "BIATHLON" in t or "BIKE" in t:
        return "Multisport (Tri, Swimrun...)"
    elif "RANDO" in t or "MARCHE" in t:
        return "Randonnée / Marche"
    else:
        return "Autres"

def get_icon_details(cat_course):
    if cat_course == "Orientation / Raid":
        return "compass", "fa"
    elif cat_course == "Trail / Nature":
        return "tree", "fa"
    elif cat_course == "Course sur route":
        return "road", "fa"
    elif cat_course == "Multisport (Tri, Swimrun...)":
        return "bicycle", "fa"
    elif cat_course == "Randonnée / Marche":
        return "blind", "fa"
    else:
        return "flag", "fa"

df_courses['Catégorie'] = df_courses['Type de course'].apply(categorize_course)

liste_courses_labels = df_courses["Label_Unique"].dropna().tolist()

# Gestion propre du paramètre d'URL ?course=...
course_url = st.query_params.get("course", None)
if course_url:
    if course_url in liste_courses_labels:
        st.session_state["sb_course_fiche"] = course_url
        st.session_state["course_jyvais_direct"] = course_url
    st.query_params.clear()

# --- FILTRAGE STRICT À DATE & AVEC INSCRITS ---
today = datetime.now()
courses_avec_inscrits = df_participations['Course_Key'].dropna().unique()

df_courses_a_date = df_courses[
    (df_courses['Course_Key'].isin(courses_avec_inscrits)) &
    (df_courses['Date_dt'].notna()) &
    (df_courses['Date_dt'] <= today)
].copy()

df_participations_a_date = df_participations[
    df_participations['Course_Key'].isin(df_courses_a_date['Course_Key'])
].copy()

# --- BANDEAU D'INDICATEURS CLÉS (COMPACT SUR PC ET MOBILE) ---
kpi_events = df_courses_a_date["Label_Unique"].nunique()
kpi_inscriptions = len(df_participations_a_date)
kpi_depts = df_courses_a_date["Dept_Code"].dropna().nunique()

st.markdown(f"""
<div style="
    display: flex;
    justify-content: space-around;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px 16px;
    background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 8px 14px;
    margin-bottom: 12px;
    font-size: 13.5px;
    color: #1e293b;
">
    <span>📅 <b>{kpi_events}</b> événements courus</span>
    <span style="color: #cbd5e1;">•</span>
    <span>✍️ <b>{kpi_inscriptions}</b> inscriptions à date</span>
    <span style="color: #cbd5e1;">•</span>
    <span>🗺️ <b>{kpi_depts}</b> départements</span>
</div>
""", unsafe_allow_html=True)

# 4. Organisation en onglets (libellés courts adaptés au mobile)
tab_agenda, tab_resultats, tab_fiche, tab_cal, tab_carte, tab_membre, tab_stats_km, tab_stats_glob = st.tabs([
    "🏃 Agenda",
    "🏅 Résultats",
    "📋 Courses", 
    "📅 Calendrier", 
    "🗺️ Carte", 
    "👤 Membres", 
    "🏆 Km",
    "📊 Stats"
])

# --- TAB 1 : AGENDA DES RAIDS DINGUES ---
with tab_agenda:
    st.subheader(f"🏃 Prochaines sorties ({titre_annees})")
    
# Encart express déclenché par le bouton "🙋‍♂️ J'y vais"
    if st.session_state.get("course_jyvais_direct") in liste_courses_labels:
        c_direct = st.session_state["course_jyvais_direct"]
        infos_dir = df_courses[df_courses["Label_Unique"] == c_direct].iloc[0]
        url_dir, stat_dir = get_lien_info_row(infos_dir)

        with st.container(border=True):
            col_t_dir, col_x_dir = st.columns([5, 1])
            with col_t_dir:
                st.markdown(f"### 🙋‍♂️ Je m'inscris au suivi : **{c_direct}**")
                st.caption(f"📍 {infos_dir['Lieu']} • 🗓 {infos_dir['Date']} • 🏃 {infos_dir['Type de course']} ({infos_dir['Détail']})")
            with col_x_dir:
                if st.button("✖ Fermer", key="close_jyvais_direct"):
                    del st.session_state["course_jyvais_direct"]
                    st.rerun()

            if stat_dir == "url":
                st.warning(f"ℹ️ **Rappel :** Cet ajout met à jour le suivi du club mais ne vaut pas inscription officielle : [Site organisateur ↗]({url_dir})")
            elif stat_dir == "complet":
                st.error("🛑 **Attention :** Épreuve notée COMPLET chez l'organisateur.")

            with st.form("form_jyvais_direct"):
                col_jd1, col_jd2 = st.columns([1.5, 1])
                with col_jd1:
                    nom_dir = st.selectbox("Ton Nom / Prénom :", liste_membres, key="sel_nom_direct") if liste_membres else st.text_input("Ton Prénom et Nom :", key="txt_nom_direct")
                with col_jd2:
                    dist_dir = st.text_input("Distance choisie (ex : 15 km) :", key="dist_direct")
                sub_dir = st.form_submit_button("✅ Enregistrer ma participation", use_container_width=True)

                if sub_dir and nom_dir:
                    nouvelle_inscr = pd.DataFrame([{
                        "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"),
                        "Date": str(infos_dir['Date']),
                        "Lieu": str(infos_dir['Lieu']),
                        "Nom_Membre": str(nom_dir),
                        "Nom_Course": str(infos_dir['Nom de la course']),
                        "Distance": str(dist_dir),
                        "Statut": "Inscrit",
                        "Resultat": ""
                    }])
                    df_updated = pd.concat([df_participations_raw, nouvelle_inscr], ignore_index=True)
                    cols_to_drop = [c for c in ['Km_Calc', 'Course_Key', 'Date_dt', 'Annee'] if c in df_updated.columns]
                    if cols_to_drop:
                        df_updated = df_updated.drop(columns=cols_to_drop)
                    conn.update(worksheet="PARTICIPATIONS", data=df_updated)
                    del st.session_state["course_jyvais_direct"]
                    st.success(f"Merci {nom_dir} ! Ta participation à **{infos_dir['Nom de la course']}** est enregistrée.")
                    st.rerun()
   
    today_date = datetime.now().date()
    courses_futures = df_courses[
        (df_courses['Date_dt'].notna()) & 
        (df_courses['Date_dt'].dt.date >= today_date)
    ].sort_values(by=['Date_dt', 'Nom de la course']).copy()

    agenda_rows = []
    for _, c_row in courses_futures.iterrows():
        c_key = c_row['Course_Key']
        annee = c_row['Annee']
        inscrits_df = df_participations[
            (df_participations['Course_Key'] == c_key) &
            (df_participations['Annee'] == annee)
        ]
        nb = len(inscrits_df)
        if nb > 0:
            groups = {}
            display_labels = {}
            for _, r in inscrits_df.iterrows():
                nom_m = str(r.get('Nom_Membre', '')).strip()
                if not nom_m:
                    continue
                raw_dist = str(r.get('Distance', '')).strip()
                if not raw_dist or raw_dist.lower() in ['0', '0.0', 'nan', 'none']:
                    k_dist = "non précisé"
                    lbl_dist = "Non précisé"
                elif raw_dist.lower() == 'x':
                    k_dist = "x"
                    lbl_dist = "x"
                else:
                    k_dist = raw_dist.lower()
                    lbl_dist = raw_dist
                
                if k_dist not in groups:
                    groups[k_dist] = []
                    display_labels[k_dist] = lbl_dist
                groups[k_dist].append(nom_m)

            sorted_keys = sorted(groups.keys(), key=lambda k: (k in ['x', 'non précisé'], k))
            lignes_html = []
            for k in sorted_keys:
                lbl_esc = html.escape(display_labels[k])
                noms_esc = ", ".join(html.escape(n) for n in groups[k])
                lignes_html.append(f"<div style='margin-bottom: 3px;'>• <b>{lbl_esc}</b> : {noms_esc}</div>")
            participants_html = "".join(lignes_html)

            days_diff = int((c_row['Date_dt'].date() - today_date).days)
            lbl_encoded = urllib.parse.quote(str(c_row['Label_Unique']))

            agenda_rows.append({
                "Date_obj": c_row['Date_dt'].date(),
                "Date_str": c_row['Date_dt'].strftime("%d/%m/%Y"),
                "Echeance_j": days_diff,
                "Nom de la course": str(c_row['Nom de la course']),
                "Lieu": str(c_row['Lieu']),
                "Discipline": str(c_row['Catégorie']),
                "Inscrits RD": nb,
                "Participants_HTML": participants_html,
                "Action_URL": f"?course={lbl_encoded}",
                "Label_Unique": str(c_row['Label_Unique'])
            })

    if not agenda_rows:
        st.info("Aucune course à venir avec des membres annoncés pour le moment. Utilise l'onglet **Courses** !")
    else:
        df_agenda = pd.DataFrame(agenda_rows).sort_values(by=["Date_obj", "Nom de la course"], ascending=[True, True]).reset_index(drop=True)
        
        col_ag1, col_ag2, col_ag3 = st.columns(3)
        with col_ag1:
            st.metric("🏁 Prochaines courses RD85", len(df_agenda))
        with col_ag2:
            st.metric("👥 Dossards engagés", int(df_agenda["Inscrits RD"].sum()))
        with col_ag3:
            prochaine = df_agenda.iloc[0]
            j_proch = int(prochaine['Echeance_j'])
            txt_proch = "🔥 Aujourd'hui !" if j_proch == 0 else ("⚡ Demain" if j_proch == 1 else f"Dans {j_proch} j")
            st.metric("Prochain départ", txt_proch, prochaine['Nom de la course'])

        table_html = """
        <table class="rd-table">
            <thead>
                <tr>
                    <th>Date</th>
                    <th>Échéance</th>
                    <th>Course & Lieu</th>
                    <th>Discipline</th>
                    <th style="text-align: center;">Inscrits</th>
                    <th>Participants par distance</th>
                    <th style="text-align: center;">Suivi club</th>
                </tr>
            </thead>
            <tbody>
        """

        for _, row_ag in df_agenda.iterrows():
            j_val = int(row_ag['Echeance_j'])
            if j_val == 0:
                badge_txt = "🔥 Aujourd'hui"
                badge_cls = "badge-j badge-urgent"
            elif j_val == 1:
                badge_txt = "⚡ Demain"
                badge_cls = "badge-j badge-urgent"
            elif j_val <= 7:
                badge_txt = f"Dans {j_val} j"
                badge_cls = "badge-j badge-urgent"
            else:
                badge_txt = f"Dans {j_val} j"
                badge_cls = "badge-j"

            course_esc = html.escape(row_ag['Nom de la course'])
            lieu_esc = html.escape(row_ag['Lieu'])
            disc_esc = html.escape(row_ag['Discipline'])

            table_html += f"""
                <tr>
                    <td data-label="Date" style="white-space: nowrap; font-weight: 600;">{row_ag['Date_str']}</td>
                    <td data-label="Échéance"><span class="{badge_cls}">{badge_txt}</span></td>
                    <td data-label="Course">
                        <div style="font-weight: 700; color: #0f172a;">{course_esc}</div>
                        <div style="font-size: 12px; color: #64748b; margin-top: 2px;">📍 {lieu_esc}</div>
                    </td>
                    <td data-label="Discipline" style="font-size: 13px; color: #475569; white-space: nowrap;">{disc_esc}</td>
                    <td data-label="Inscrits" style="text-align: center;"><span class="badge-count">{row_ag['Inscrits RD']}</span></td>
                    <td data-label="Participants" style="line-height: 1.45; min-width: 260px;">{row_ag['Participants_HTML']}</td>
                    <td data-label="Action" style="text-align: center;"><a class="btn-jyvais" href="{row_ag['Action_URL']}" target="_self">🙋‍♂️ J'y vais</a></td>
                </tr>
            """

        table_html += """
            </tbody>
        </table>
        """
        table_html_clean = "\n".join(line.strip() for line in table_html.splitlines() if line.strip())
        st.markdown(table_html_clean, unsafe_allow_html=True)

        st.divider()

        st.markdown("#### ⚡ Déclarer ma participation rapidement")
        with st.expander("👉 Ajouter ma présence à l'une de ces sorties", expanded=False):
            col_f1, col_f2 = st.columns([2, 1])
            with col_f1:
                course_ag_choisie = st.selectbox(
                    "Sélectionne la course :", 
                    df_agenda["Label_Unique"].tolist(),
                    key="sel_course_agenda"
                )
            with col_f2:
                membre_ag_choisi = st.selectbox(
                    "Ton nom / prénom :", 
                    liste_membres,
                    key="sel_membre_agenda"
                ) if liste_membres else st.text_input("Ton prénom et nom :", key="txt_membre_agenda")
            
            if course_ag_choisie:
                infos_c_ag = df_courses[df_courses["Label_Unique"] == course_ag_choisie].iloc[0]
                url_ag, statut_ag = get_lien_info_row(infos_c_ag)
                if statut_ag == "url":
                    st.warning(f"ℹ️ **Rappel :** Cet ajout met à jour le suivi du club mais ne vaut pas inscription officielle : [Réserver ton dossard sur le site organisateur ↗️]({url_ag})")
                elif statut_ag == "complet":
                    st.error("🛑 **Attention :** Cette épreuve est notée COMPLET chez l'organisateur.")
                else:
                    st.info("ℹ️ Cet ajout met uniquement à jour le fichier de suivi du club (qui court où) et ne fait pas l'inscription auprès de l'organisateur.")
            
            col_d1, col_d2 = st.columns([2, 1])
            with col_d1:
                dist_ag = st.text_input("Distance choisie (ex : 15 km, 24 km...) :", key="dist_agenda")
            with col_d2:
                st.write("")
                btn_ag_submit = st.button("Enregistrer ma participation", key="btn_agenda_submit", use_container_width=True)

            if btn_ag_submit and course_ag_choisie and membre_ag_choisi:
                infos_c = df_courses[df_courses["Label_Unique"] == course_ag_choisie].iloc[0]
                nouvelle_inscription = pd.DataFrame([{
                    "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "Date": str(infos_c['Date']),
                    "Lieu": str(infos_c['Lieu']),
                    "Nom_Membre": str(membre_ag_choisi),
                    "Nom_Course": str(infos_c['Nom de la course']),
                    "Distance": str(dist_ag),
                    "Statut": "Inscrit",
                    "Resultat": ""
                }])
                df_updated = pd.concat([df_participations_raw, nouvelle_inscription], ignore_index=True)
                cols_to_drop = [c for c in ['Km_Calc', 'Course_Key', 'Date_dt', 'Annee'] if c in df_updated.columns]
                if cols_to_drop:
                    df_updated = df_updated.drop(columns=cols_to_drop)
                conn.update(worksheet="PARTICIPATIONS", data=df_updated)
                st.success(f"Merci {membre_ag_choisi} ! Ta participation à **{infos_c['Nom de la course']}** a été ajoutée au suivi du club.")
                st.rerun()

# --- TAB 2 : DERNIERS RÉSULTATS (DU PLUS RÉCENT AU PLUS ANCIEN) ---
with tab_resultats:
    st.subheader(f"🏅 Derniers résultats du club ({titre_annees})")

    today_date_res = datetime.now().date()
    df_res_base = df_participations[
        (df_participations['Date_dt'].notna()) &
        (df_participations['Date_dt'].dt.date <= today_date_res)
    ].copy()

    if df_res_base.empty:
        st.info("Aucune course passée avec des membres enregistrés sur cette sélection.")
    else:
        col_r_f1, col_r_f2 = st.columns([1.5, 1.5])
        with col_r_f1:
            filtre_res_uniquement = st.checkbox(
                "🏆 Uniquement les lignes avec un résultat saisi",
                value=False,
                key="chk_only_results"
            )
        with col_r_f2:
            membres_res_liste = ["Tous les membres"] + sorted(
                df_res_base['Nom_Membre'].dropna().unique().tolist(),
                key=lambda x: strip_accents(x)
            )
            filtre_membre_res = st.selectbox("👤 Filtrer par membre :", membres_res_liste, key="sel_membre_res")

        if filtre_res_uniquement:
            df_res_base = df_res_base[df_res_base['Resultat'].astype(str).str.strip() != ""].copy()

        if filtre_membre_res != "Tous les membres":
            df_res_base = df_res_base[df_res_base['Nom_Membre'] == filtre_membre_res].copy()

        if df_res_base.empty:
            st.info("Aucun résultat ne correspond à ce filtre.")
        else:
            df_c_meta = df_courses[['Course_Key', 'Annee', 'Catégorie', 'Lieu']].drop_duplicates(subset=['Course_Key', 'Annee'])
            df_res_merged = df_res_base.merge(df_c_meta, on=['Course_Key', 'Annee'], how='left', suffixes=('', '_ref'))
            df_res_merged['Catégorie'] = df_res_merged['Catégorie'].fillna('Autres')

            nb_courses_res = df_res_merged[['Course_Key', 'Annee', 'Date']].drop_duplicates().shape[0]
            nb_podiums = sum(
                1 for v in df_res_merged['Resultat']
                if get_rank_number(v) in [1, 2, 3]
            )

            col_kr1, col_kr2, col_kr3 = st.columns(3)
            with col_kr1:
                st.metric("🏁 Courses courues", nb_courses_res)
            with col_kr2:
                st.metric("👥 Participations", len(df_res_merged))
            with col_kr3:
                st.metric("🏆 Podiums (Top 3)", nb_podiums)

            df_res_merged = df_res_merged.sort_values(
                by=['Date_dt', 'Nom_Course', 'Km_Calc', 'Nom_Membre'],
                ascending=[False, True, False, True]
            )

            table_res_html = """
            <table class="rd-table" style="margin-top: 10px;">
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

            grouped_courses = df_res_merged.groupby(['Date_dt', 'Nom_Course', 'Annee'], sort=False)
            for (dt_val, nom_course, annee_val), grp in grouped_courses:
                date_str = dt_val.strftime("%d/%m/%Y") if pd.notna(dt_val) else ""
                lieu_val = str(grp['Lieu'].iloc[0]).strip()
                if not lieu_val and 'Lieu_ref' in grp.columns:
                    lieu_val = str(grp['Lieu_ref'].iloc[0]).strip()
                disc_val = str(grp['Catégorie'].iloc[0]).strip()

                lignes_membres = []
                for _, rm in grp.iterrows():
                    nom_esc = html.escape(str(rm['Nom_Membre']).strip())
                    dist_raw = str(rm.get('Distance', '')).strip()
                    dist_txt = f" ({html.escape(dist_raw)})" if dist_raw and dist_raw.lower() not in ['x', '0', '0.0', 'nan', 'none'] else ""
                    res_raw = str(rm.get('Resultat', '')).strip()
                    statut_raw = str(rm.get('Statut', '')).strip()

                    if res_raw:
                        res_fmt = html.escape(format_resultat_avec_emoji(res_raw))
                        rk = get_rank_number(res_raw)
                        cls_badge = "badge-res badge-podium" if rk in [1, 2, 3] else "badge-res"
                        badge_html = f'<span class="{cls_badge}">{res_fmt}</span>'
                    else:
                        badge_html = f'<span style="color: #64748b; font-size: 12.5px;">({html.escape(statut_raw)})</span>' if statut_raw else ""

                    lignes_membres.append(
                        f"<div style='margin-bottom: 4px;'>• <b>{nom_esc}</b>{dist_txt} {badge_html}</div>"
                    )

                membres_block = "".join(lignes_membres)
                table_res_html += f"""
                    <tr>
                        <td data-label="Date" style="white-space: nowrap; font-weight: 600;">{date_str}</td>
                        <td data-label="Course">
                            <div style="font-weight: 700; color: #0f172a;">{html.escape(str(nom_course))}</div>
                            <div style="font-size: 12px; color: #64748b; margin-top: 2px;">📍 {html.escape(lieu_val)}</div>
                        </td>
                        <td data-label="Discipline" style="font-size: 13px; color: #475569; white-space: nowrap;">{html.escape(disc_val)}</td>
                        <td data-label="Résultats" style="line-height: 1.45; min-width: 280px;">{membres_block}</td>
                    </tr>
                """

            table_res_html += """
                </tbody>
            </table>
            """
            table_res_clean = "\n".join(line.strip() for line in table_res_html.splitlines() if line.strip())
            st.markdown(table_res_clean, unsafe_allow_html=True)

# --- TAB 3 : FICHE COURSE & PARTICIPATION ---
with tab_fiche:
    st.subheader("📅 Sélectionner une course")
    if len(liste_courses_labels) == 0:
        st.info("Aucune course disponible pour la sélection en cours.")
    else:
        if "sb_course_fiche" not in st.session_state or st.session_state["sb_course_fiche"] not in liste_courses_labels:
            st.session_state["sb_course_fiche"] = liste_courses_labels[0]

        col1, col2 = st.columns([1.4, 1])

        with col1:
            course_choisie = st.selectbox(
                "Quelle course t'intéresse ?", 
                liste_courses_labels, 
                key="sb_course_fiche"
            )

            if course_choisie:
                infos = df_courses[df_courses["Label_Unique"] == course_choisie].iloc[0]
                st.write(f"📍 **Lieu :** {infos['Lieu']}")
                st.write(f"🗓 **Date :** {infos['Date']}")
                st.write(f"🏃 **Type :** {infos['Type de course']} ({infos['Détail']})")
                
                date_inscr = ""
                for col in infos.index:
                    col_low = str(col).strip().lower()
                    if "date" in col_low and "inscription" in col_low:
                        val_inscr = str(infos[col]).strip()
                        if val_inscr and val_inscr.lower() not in ["nan", "none", ""]:
                            date_inscr = val_inscr
                            break
                if date_inscr:
                    st.write(f"🎟️ **Ouverture des inscriptions :** {date_inscr}")
                
                url_officielle, statut_lien = get_lien_info_row(infos)
                if statut_lien == "url":
                    st.markdown(f"🔗 **Site officiel de l'organisateur :** [Accéder aux inscriptions officielles ↗️]({url_officielle})")
                elif statut_lien == "complet":
                    st.markdown("🛑 **Statut organisateur :** `COMPLET`")
                elif statut_lien == "texte_seul":
                    st.caption("ℹ️ *Pour rendre ce lien cliquable, assure-toi que la colonne `Lien_Web` est bien active dans le Google Sheet.*")

        with col2:
            if course_choisie:
                infos = df_courses[df_courses["Label_Unique"] == course_choisie].iloc[0]
                img_source = get_event_image(infos)
                if img_source:
                    try:
                        st.image(img_source, use_container_width=True)
                        with st.expander("🔍 Agrandir l'affiche"):
                            st.image(img_source, use_container_width=True)
                    except Exception:
                        st.caption("⚠️ Impossible de charger l'affiche de l'événement.")

        if course_choisie:
            infos = df_courses[df_courses["Label_Unique"] == course_choisie].iloc[0]
            url_officielle, statut_lien = get_lien_info_row(infos)

            st.divider()
            st.subheader("👥 Membres du club déjà annoncés :")
            c_key_choisie = clean_course_key(infos["Nom de la course"])
            inscrits = df_participations[
                (df_participations["Course_Key"] == c_key_choisie) &
                (df_participations["Annee"] == infos["Annee"])
            ]
            
            if inscrits.empty:
                st.info("Aucun Raid Dingue n'a encore annoncé sa participation. Sois le premier !")
            else:
                disp_cols = [c for c in ["Nom_Membre", "Distance", "Statut", "Resultat"] if c in inscrits.columns]
                st.dataframe(inscrits[disp_cols].astype(str), hide_index=True, use_container_width=True)
                
            st.divider()
            st.subheader("🙋‍♂️ Déclarer ma présence (suivi interne du club)")
            
            if statut_lien == "url":
                st.warning(
                    f"ℹ️ **Important :** Remplir ce formulaire met uniquement à jour **le tableau de suivi du club** (qui court où, covoiturage) "
                    f"et **ne vaut pas inscription officielle** auprès de l'organisateur.\n\n"
                    f"👉 **Pense à réserver ton dossard en parallèle :** [Aller sur le site officiel d'inscription ↗️]({url_officielle})"
                )
            elif statut_lien == "complet":
                st.error(
                    "🛑 **Attention :** Cette course est affichée comme **COMPLET** chez l'organisateur. "
                    "Ce formulaire met uniquement à jour le suivi du club : ne l'utilise que si tu as déjà ton dossard !"
                )
            else:
                st.info(
                    "ℹ️ **À noter :** Ce formulaire met uniquement à jour **le fichier de suivi du club** (qui court où) "
                    "et **ne réalise pas ton inscription officielle** auprès des organisateurs."
                )

            with st.form("form_inscription"):
                nom = st.selectbox("Sélectionne ton Nom / Prénom", liste_membres) if liste_membres else st.text_input("Ton Prénom et Nom")
                distance = st.text_input("Distance choisie (ex : 12 km)")
                submit = st.form_submit_button("Enregistrer ma participation au club", use_container_width=True)
                
                if submit and nom:
                    nouvelle_inscription = pd.DataFrame([{
                        "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"), "Date": str(infos['Date']), "Lieu": str(infos['Lieu']),            
                        "Nom_Membre": str(nom), "Nom_Course": str(infos['Nom de la course']), "Distance": str(distance), "Statut": "Inscrit", "Resultat": ""
                    }])
                    df_updated = pd.concat([df_participations_raw, nouvelle_inscription], ignore_index=True)
                    cols_to_drop = [c for c in ['Km_Calc', 'Course_Key', 'Date_dt', 'Annee'] if c in df_updated.columns]
                    if cols_to_drop:
                        df_updated = df_updated.drop(columns=cols_to_drop)
                    conn.update(worksheet="PARTICIPATIONS", data=df_updated)
                    st.success(f"Merci {nom} ! Ta participation a été ajoutée au suivi du club.")
                    st.rerun()

# --- TAB 4 : CALENDRIER VISUEL ---
with tab_cal:
    st.subheader(f"📅 Vue Calendrier Mensuel ({titre_annees})")
    
    now_cal = datetime.now()
    saisons_sorted = sorted(saisons_selectionnees)
    default_year_idx = saisons_sorted.index(now_cal.year) if now_cal.year in saisons_sorted else 0
    default_month_idx = now_cal.month - 1

    col_y, col_m, col_f1, col_f2 = st.columns([1, 1, 2, 2])
    with col_y:
        annee_cal = st.selectbox("Année :", saisons_sorted, index=default_year_idx, key="sel_annee_cal")
    with col_m:
        mois_selectionne = st.selectbox("Mois :", range(1, 13), index=default_month_idx, format_func=lambda m: f"{MOIS_FR[m]} {annee_cal}", key="sel_mois_cal")
    with col_f1:
        cat_choices_cal = ["Toutes les courses"] + sorted(df_courses['Catégorie'].unique().tolist())
        filtre_type_cal = st.selectbox("🎯 Filtrer par discipline :", cat_choices_cal, key="cal_type")
    with col_f2:
        st.write("")
        filtre_inscrits_cal = st.checkbox("🚩 Courses avec RD inscrits uniquement", key="cal_rd")

    cal = calendar.Calendar(firstweekday=0)
    month_days = cal.monthdayscalendar(annee_cal, mois_selectionne)

    html_code = f"""<!DOCTYPE html>
<html><head><style>
    body {{ margin: 0; padding-top: 10px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    .cal-table {{ width: 100%; min-width: 680px; border-collapse: collapse; table-layout: fixed; }}
    .cal-th {{ background-color: #0066cc; color: white; text-align: center; padding: 8px; font-size: 12px; font-weight: bold; border: 1px solid #0055b3; }}
    .cal-td {{ border: 1px solid #ddd; vertical-align: top; height: 100px; padding: 4px; background-color: #ffffff; position: relative; }}
    .cal-empty {{ background-color: #f8f9fa; }}
    .day-num {{ font-weight: bold; font-size: 12px; color: #444; margin-bottom: 4px; }}
    .event-card {{ position: relative; padding: 4px 6px; margin-bottom: 4px; border-radius: 4px; font-size: 11px; cursor: pointer; }}
    .event-red {{ background-color: #ffe6e6; color: #cc0000; border-left: 3px solid #cc0000; font-weight: bold; }}
    .event-blue {{ background-color: #e6f0ff; color: #004085; border-left: 3px solid #0066cc; }}
    .tooltip-content {{ visibility: hidden; width: 210px; background-color: #1e293b; color: #ffffff; text-align: left; border-radius: 6px; padding: 8px 10px; position: absolute; z-index: 999; bottom: 100%; left: 50%; transform: translateX(-50%); box-shadow: 0px 4px 12px rgba(0,0,0,0.3); font-size: 11px; line-height: 1.4; white-space: normal; opacity: 0; transition: opacity 0.15s ease-in-out; margin-bottom: 6px; pointer-events: none; }}
    .event-card:hover .tooltip-content {{ visibility: visible; opacity: 1; }}
    a {{ text-decoration: none; color: inherit; display: block; }}
</style></head><body>
<table class="cal-table"><thead><tr><th class="cal-th">LUN</th><th class="cal-th">MAR</th><th class="cal-th">MER</th><th class="cal-th">JEU</th><th class="cal-th">VEN</th><th class="cal-th">SAM</th><th class="cal-th">DIM</th></tr></thead><tbody>"""

    for week in month_days:
        html_code += "<tr>"
        for day in week:
            if day == 0:
                html_code += '<td class="cal-td cal-empty"></td>'
            else:
                date_target = pd.Timestamp(year=annee_cal, month=mois_selectionne, day=day)
                courses_jour = df_courses[df_courses['Date_dt'] == date_target]
                cell_content = f'<div class="day-num">{day}</div>'
                
                for _, row in courses_jour.iterrows():
                    nom_raw = str(row['Nom de la course'])
                    c_key = str(row['Course_Key'])
                    
                    if filtre_type_cal != "Toutes les courses" and row['Catégorie'] != filtre_type_cal:
                        continue
                    
                    inscrits_df = df_participations[
                        (df_participations['Course_Key'] == c_key) &
                        (df_participations['Annee'] == annee_cal)
                    ]
                    inscrits_liste = inscrits_df['Nom_Membre'].tolist()
                    nb_inscrits = len(inscrits_liste)
                    
                    if filtre_inscrits_cal and nb_inscrits == 0:
                        continue
                        
                    nom_c = html.escape(nom_raw)
                    inscrits_html = f"<br><b>👥 Inscrits ({nb_inscrits}) :</b><br>" + ", ".join([html.escape(str(m)) for m in inscrits_liste]) if nb_inscrits > 0 else "<br><i>Aucun membre inscrit</i>"
                    tooltip_body = f"<b>{nom_c}</b><br>📍 {html.escape(str(row['Lieu']))}<br>🏃 {html.escape(str(row['Type de course']))} ({html.escape(str(row['Détail']))}){inscrits_html}<br><br><span style='color: #38bdf8; font-weight: bold;'>👉 Clic pour ouvrir la fiche</span>"
                    
                    lbl_encoded = urllib.parse.quote(str(row['Label_Unique']))
                    url_dest = f"?course={lbl_encoded}"
                    
                    if nb_inscrits > 0:
                        cell_content += f'<a href="{url_dest}" target="_blank"><div class="event-card event-red">🔴 {nom_c} ({nb_inscrits})<div class="tooltip-content">{tooltip_body}</div></div></a>'
                    else:
                        cell_content += f'<a href="{url_dest}" target="_blank"><div class="event-card event-blue">🏃 {nom_c}<div class="tooltip-content">{tooltip_body}</div></div></a>'
                        
                html_code += f'<td class="cal-td">{cell_content}</td>'
        html_code += "</tr>"

    html_code += "</tbody></table></body></html>"
    components.html(html_code, height=620, scrolling=True)

    st.divider()
    st.markdown("#### ⚡ Accès direct & Déclaration de participation sur ce mois")
    courses_du_mois = df_courses[
        (df_courses['Date_dt'].dt.year == annee_cal) & 
        (df_courses['Date_dt'].dt.month == mois_selectionne)
    ]
    if courses_du_mois.empty:
        st.info("Aucune course programmée sur ce mois.")
    else:
        labels_ce_mois = courses_du_mois["Label_Unique"].tolist()
        c_rapide = st.selectbox("Choisir une course du calendrier :", labels_ce_mois, key="sel_rapide_cal")
        if c_rapide:
            infos_r = courses_du_mois[courses_du_mois["Label_Unique"] == c_rapide].iloc[0]
            col_r1, col_r2 = st.columns([2, 1])
            with col_r1:
                st.write(f"📍 **Lieu :** {infos_r['Lieu']}")
                st.write(f"🗓 **Date :** {infos_r['Date']}")
                st.write(f"🏃 **Discipline :** {infos_r['Type de course']} ({infos_r['Détail']})")
                url_r, stat_r = get_lien_info_row(infos_r)
                if stat_r == "url":
                    st.markdown(f"🔗 **Site officiel :** [Accéder aux inscriptions ↗️]({url_r})")
                
                c_key_r = clean_course_key(infos_r['Nom de la course'])
                inscrits_r = df_participations[
                    (df_participations["Course_Key"] == c_key_r) &
                    (df_participations["Annee"] == infos_r["Annee"])
                ]
                if not inscrits_r.empty:
                    st.write(f"👥 **Inscrits RD ({len(inscrits_r)}) :** " + ", ".join(inscrits_r["Nom_Membre"].tolist()))
                else:
                    st.write("👥 **Inscrits RD :** Aucun pour le moment")
            with col_r2:
                with st.expander("🙋‍♂️ Déclarer ma présence à cette course", expanded=False):
                    st.caption("Met à jour le suivi du club (ne fait pas l'inscription officielle).")
                    with st.form(f"form_cal_rapide_{c_key_r}"):
                        nom_r = st.selectbox("Membre", liste_membres, key=f"nom_{c_key_r}") if liste_membres else st.text_input("Nom", key=f"nom_{c_key_r}")
                        dist_r = st.text_input("Distance choisie", key=f"dist_{c_key_r}")
                        sub_r = st.form_submit_button("Enregistrer ma participation", use_container_width=True)
                        if sub_r and nom_r:
                            nouvelle_inscr = pd.DataFrame([{
                                "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"), "Date": str(infos_r['Date']), "Lieu": str(infos_r['Lieu']),            
                                "Nom_Membre": str(nom_r), "Nom_Course": str(infos_r['Nom de la course']), "Distance": str(dist_r), "Statut": "Inscrit", "Resultat": ""
                            }])
                            df_updated = pd.concat([df_participations_raw, nouvelle_inscr], ignore_index=True)
                            cols_to_drop = [c for c in ['Km_Calc', 'Course_Key', 'Date_dt', 'Annee'] if c in df_updated.columns]
                            if cols_to_drop:
                                df_updated = df_updated.drop(columns=cols_to_drop)
                            conn.update(worksheet="PARTICIPATIONS", data=df_updated)
                            st.success(f"Merci {nom_r} ! Participation ajoutée au suivi.")
                            st.rerun()

# --- TAB 5 : CARTE INTERACTIVE & PANNEAU DROIT ---
with tab_carte:
    st.subheader("🗺️ Localisation des courses & Détails")
    
    col_c1, col_c2, col_c3 = st.columns([2, 2, 2])
    
    with col_c1:
        cat_choices = ["Toutes les courses"] + sorted(df_courses['Catégorie'].unique().tolist())
        filtre_type = st.selectbox("🎯 Filtrer par discipline :", cat_choices)
        
    dates_valides = df_courses['Date_dt'].dropna()
    min_d = dates_valides.min().date() if not dates_valides.empty else date(min(saisons_selectionnees), 1, 1)
    max_d = dates_valides.max().date() if not dates_valides.empty else date(max(saisons_selectionnees), 12, 31)
    
    with col_c2:
        plage_dates = st.date_input("🗓️ Plage de dates :", value=(min_d, max_d), min_value=min_d, max_value=max_d)
        
    with col_c3:
        st.write("")
        filtre_inscrits = st.checkbox("🚩 Courses avec Raids Dingues uniquement", value=False)
        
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
                
                popup_html = f"<div style='font-family: sans-serif; width: 180px;'><b>{html.escape(nom_c)}</b><br>📅 {row['Date']}<br>📍 {row['Lieu']}<br>🏃 {row['Type de course']}<br><small>{row['Détail']}</small><br><b>👥 Inscrits : {nb_inscrits}</b></div>"
                
                folium.Marker(
                    location=[lat, lon], popup=folium.Popup(popup_html, max_width=220),
                    tooltip=f"{row['Label_Unique']} ({row['Date']})", name=str(row['Label_Unique']),
                    icon=folium.Icon(color=icon_color, icon=icon_name, prefix=icon_prefix)
                ).add_to(m)
                
        map_data = st_folium(m, width="100%", height=500, key="map_courses_v8", returned_objects=["last_object_clicked_tooltip"])
    
    with col_details:
        st.write("### 📜 Palmarès de la course")
        course_cliquee_label = None
        if map_data and map_data.get("last_object_clicked_tooltip"):
            clicked_tooltip = map_data["last_object_clicked_tooltip"]
            course_cliquee_label = clicked_tooltip.rsplit(" (", 1)[0].strip()
        
        if not course_cliquee_label:
            st.info("👈 Touche un marqueur de la carte pour afficher la liste des participants.")
        else:
            infos_matches = df_courses[df_courses["Label_Unique"] == course_cliquee_label]
            if infos_matches.empty:
                c_nom_clean = course_cliquee_label.rsplit(" (", 1)[0].strip()
                infos_matches = df_courses[df_courses["Nom de la course"] == c_nom_clean]
            
            if not infos_matches.empty:
                infos_selected = infos_matches.iloc[0]
                st.markdown(f"**Événement :** {infos_selected['Label_Unique']}")
                c_key = clean_course_key(infos_selected['Nom de la course'])
                inscrits_course = df_participations[
                    (df_participations["Course_Key"] == c_key) &
                    (df_participations["Annee"] == infos_selected["Annee"])
                ]
                
                if inscrits_course.empty:
                    st.warning("Aucun Raid Dingue n'est encore annoncé pour cette course.")
                    st.write(f"🔗 [Ouvrir la fiche de {infos_selected['Nom de la course']}](?course={urllib.parse.quote(str(infos_selected['Label_Unique']))})")
                else:
                    st.success(f"👥 {len(inscrits_course)} participant(s)")
                    inscrits_course = inscrits_course.sort_values(by="Km_Calc", ascending=False)
                    disp_cols_c = [c for c in ["Nom_Membre", "Distance", "Resultat"] if c in inscrits_course.columns]
                    st.dataframe(inscrits_course[disp_cols_c].astype(str), hide_index=True, use_container_width=True)

    if diagnostic_gps:
        df_diag = pd.DataFrame(diagnostic_gps)
        non_places = df_diag[df_diag["Latitude"].isna()]
        with st.expander(f"🛠️ Contrôle GPS des courses ({len(df_diag) - len(non_places)}/{len(df_diag)} placées sur la carte)", expanded=False):
            if not non_places.empty:
                st.warning(f"⚠️ **{len(non_places)} course(s)** n'ont pas pu être placées (ex : lieu marqué `??` ou ville introuvable).")
            st.caption("💡 Astuce : pour forcer la position exacte d'un départ (forêt, base de loisirs, étranger), ajoute une colonne **GPS** dans Google Sheets et colle les coordonnées copiées depuis Google Maps (ex : `46.6705, -1.4265`).")
            st.dataframe(df_diag, hide_index=True, use_container_width=True)

# --- TAB 6 : FICHE MEMBRE ET SUIVI ---
with tab_membre:
    st.subheader("👤 Suivi individuel des membres")
    membres_dispos = liste_membres if liste_membres else sorted(df_participations["Nom_Membre"].dropna().unique().tolist())
    
    if not membres_dispos: 
        st.info("Aucun membre disponible.")
    else:
        col_sel, col_pic = st.columns([2, 1.4])
        with col_sel:
            membre_choisi = st.selectbox("Sélectionner un membre des Raids Dingues :", membres_dispos)
        
        if membre_choisi:
            photo_path = None
            m_clean = strip_accents(membre_choisi)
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
            
            with col_pic:
                if photo_path:
                    st.image(photo_path, width=320)
                
            p_membre = df_participations[df_participations["Nom_Membre"].apply(strip_accents) == strip_accents(membre_choisi)] if not df_participations.empty else pd.DataFrame()
            
            if p_membre.empty: 
                st.info(f"{membre_choisi} n'a aucune inscription pour la sélection {titre_annees}.")
            else:
                st.metric(f"Total d'inscriptions ({titre_annees})", len(p_membre))
                df_c_sub = df_courses[["Course_Key", "Annee", "Type de course"]].drop_duplicates()
                details_membre = p_membre.merge(df_c_sub, on=["Course_Key", "Annee"], how="left")
                
                details_membre = details_membre.sort_values(by="Date_dt", ascending=False, na_position="last").copy()
                
                details_membre['Resultat'] = details_membre['Resultat'].apply(format_resultat_avec_emoji)
                disp_cols_m = [c for c in ["Date", "Nom_Course", "Lieu", "Type de course", "Distance", "Statut", "Resultat"] if c in details_membre.columns]
                
                for col in disp_cols_m:
                    details_membre[col] = details_membre[col].fillna("").astype(str)
                
                def style_rank_rows(row):
                    rank = get_rank_number(row.get('Resultat', ''))
                    if rank == 1:
                        return ['background-color: #fef08a; color: #854d0e; font-weight: bold;'] * len(row)
                    elif rank == 2:
                        return ['background-color: #e2e8f0; color: #334155; font-weight: bold;'] * len(row)
                    elif rank == 3:
                        return ['background-color: #ffedd5; color: #9a3412; font-weight: bold;'] * len(row)
                    return [''] * len(row)

                styled_details = details_membre[disp_cols_m].style.apply(style_rank_rows, axis=1)
                st.dataframe(styled_details, hide_index=True, use_container_width=True)

# --- TAB 7 : CLASSEMENT KILOMETRIQUE ---
with tab_stats_km:
    col_km_title, col_km_metric = st.columns([2, 1])
    
    mots_valides = ['terminé', 'termine', 'finisher']
    df_finishers = df_participations[df_participations['Statut'].astype(str).str.strip().str.lower().isin(mots_valides)]
    
    total_km_club = df_finishers['Km_Calc'].sum() if not df_finishers.empty else 0.0

    with col_km_title:
        st.subheader(f"🏆 Classement Kilométrique du Club ({titre_annees})")
    with col_km_metric:
        st.metric("Total kilomètres parcourus", f"{total_km_club:.1f} km")
    
    if df_finishers.empty: 
        st.info("Aucun membre n'a encore le statut 'Terminé' ou 'Finisher'. Les kilomètres ne sont pas encore comptabilisés.")
    else:
        stats_membres = df_finishers.groupby("Nom_Membre").agg(
            Courses_Totales=('Nom_Course', 'count'),
            Km_Parcourus=('Km_Calc', 'sum')
        ).reset_index()
        
        stats_membres['Key_Match'] = stats_membres['Nom_Membre'].apply(strip_accents)
        
        if not df_membres_clean.empty:
            stats_membres = stats_membres.merge(df_membres_clean, on='Key_Match', how='left')
            sexe_map = {'H': '👨 Homme', 'F': '👩 Femme'}
            stats_membres['Sexe'] = stats_membres['Sexe_Clean'].map(sexe_map).fillna('❓ Non renseigné')
            stats_membres = stats_membres.drop(columns=['Key_Match', 'Sexe_Clean'])
        else:
            stats_membres['Sexe'] = '❓ Non renseigné'
            
        stats_membres = stats_membres.sort_values(by=['Km_Parcourus', 'Nom_Membre'], ascending=[False, True]).reset_index(drop=True)
        
        podium_emojis = {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}
        stats_membres.insert(0, 'Classement', [podium_emojis.get(i, str(i)) for i in range(1, len(stats_membres) + 1)])
        
        stats_display = stats_membres.rename(columns={
            'Nom_Membre': 'Membre',
            'Courses_Totales': 'Nb Courses Terminées',
            'Km_Parcourus': 'Distance Totale (km)'
        })[['Classement', 'Membre', 'Sexe', 'Nb Courses Terminées', 'Distance Totale (km)']]
        
        stats_display['Distance Totale (km)'] = stats_display['Distance Totale (km)'].round(1)
        
        def style_rows(row):
            if 'Femme' in str(row['Sexe']):
                return ['background-color: #fef9c3; color: #1e293b; font-weight: 500;'] * len(row)
            return [''] * len(row)
            
        st.dataframe(
            stats_display.style.apply(style_rows, axis=1).format({'Distance Totale (km)': '{:.1f} km'}),
            use_container_width=True,
            hide_index=True
        )

# --- TAB 8 : STATISTIQUES GLOBALES ---
with tab_stats_glob:
    st.subheader(f"📊 Statistiques Récapitulatives (Événements courus à date — {titre_annees})")
    
    if df_courses_a_date.empty:
        st.info("Aucun événement couru avec des inscrits à ce jour.")
    else:
        col_s_left, col_s_right = st.columns([1, 1])
        
        with col_s_left:
            col_m_title, col_m_metric = st.columns([2, 1])
            counts_by_month = []
            for m_num in range(1, 13):
                nb_m = len(df_courses_a_date[df_courses_a_date['Date_dt'].dt.month == m_num])
                counts_by_month.append({
                    "Mois": MOIS_FR[m_num],
                    "Nombre de manifestations": nb_m
                })
                
            df_month_stats = pd.DataFrame(counts_by_month)
            total_manifestations = df_month_stats["Nombre de manifestations"].sum()
            
            with col_m_title:
                st.write("#### 📅 Nombre de manifestations par mois (à date)")
            with col_m_metric:
                st.metric("Total événements", total_manifestations)
            
            df_month_stats_total = pd.concat([
                df_month_stats,
                pd.DataFrame([{"Mois": "TOTAL", "Nombre de manifestations": total_manifestations}])
            ], ignore_index=True)
            
            st.dataframe(df_month_stats_total, hide_index=True, use_container_width=True)
            st.write("")
            
            df_depts = df_courses_a_date['Dept_Code'].dropna().value_counts().reset_index()
            df_depts.columns = ['Code_Dept', 'Nombre de courses']
            
            df_depts['Lieu des courses'] = df_depts['Code_Dept'].apply(
                lambda code: f"{code} - {DEPTS_NAMES.get(code, 'Inconnu')}"
            )
            
            df_depts = df_depts.sort_values(by='Code_Dept').copy()
            
            col_d_title, col_d_metric = st.columns([2, 1])
            with col_d_title:
                st.write("#### 🗺️ Lieu des courses (Départements à date)")
            with col_d_metric:
                st.metric("Départements distincts", len(df_depts))
                
            st.dataframe(df_depts[['Lieu des courses', 'Nombre de courses']], hide_index=True, use_container_width=True)

        with col_s_right:
            st.write("#### 👥 Participants & Kilomètres par manifestation (à date)")
            
            total_participants = len(df_participations_a_date)
            mots_valides = ['terminé', 'termine', 'finisher']
            
            df_participations_a_date_temp = df_participations_a_date.copy()
            df_participations_a_date_temp['Km_Finisher'] = df_participations_a_date_temp.apply(
                lambda r: r['Km_Calc'] if str(r['Statut']).strip().lower() in mots_valides else 0.0, 
                axis=1
            )
            total_km_a_date = df_participations_a_date_temp['Km_Finisher'].sum()
            
            col_p1, col_p2 = st.columns(2)
            with col_p1:
                st.metric("Total participants à date", total_participants)
            with col_p2:
                st.metric("Total km réalisés", f"{total_km_a_date:.1f} km")
            
            if df_participations_a_date.empty:
                st.info("Aucune participation enregistrée à date.")
            else:
                df_part_course = df_participations_a_date_temp.groupby("Nom_Course").agg(
                    Nb_Participants=('Nom_Membre', 'count'),
                    Total_Km=('Km_Finisher', 'sum')
                ).reset_index()
                
                df_part_course = df_part_course.sort_values(by="Nb_Participants", ascending=False)
                
                df_part_display = df_part_course.rename(columns={
                    'Nom_Course': 'Manifestation',
                    'Nb_Participants': 'Nombre de participants',
                    'Total_Km': 'Km réalisés (Finishers)'
                })[['Manifestation', 'Nombre de participants', 'Km réalisés (Finishers)']]
                
                st.dataframe(
                    df_part_display.style.format({'Km réalisés (Finishers)': '{:.1f} km'}), 
                    hide_index=True, 
                    use_container_width=True
                )

            st.write("#### 🗺️ Carte des départements visités")
            geojson_data = None
            try:
                geojson_data = load_geojson_depts()
            except Exception:
                geojson_data = None
            
            if geojson_data and not df_depts.empty:
                try:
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
                        geojson_data,
                        style_function=style_depts,
                        tooltip=folium.GeoJsonTooltip(fields=['code', 'nom'], aliases=['Dept:', 'Nom:'])
                    ).add_to(m_depts)
                    
                    st_folium(m_depts, width="100%", height=380, key="map_depts_visited_v6")
                except Exception as e:
                    st.warning(f"Erreur d'affichage de la carte : {e}")
            else:
                st.info("Données de départements en cours de chargement...")

# ================= PIED DE PAGE : FRISE DES SPORTS =================
st.write("")

frise_b64 = get_img_base64(["frise_sports.png", "frise_sports.jpg", "frise.png", "frise.jpg"])

if frise_b64:
    st.markdown(f"""
    <div style="
        background-color: #990d0d;
        border-radius: 10px;
        padding: 12px 16px;
        margin-top: 20px;
        text-align: center;
        box-shadow: 0 3px 10px rgba(0,0,0,0.12);
    ">
        <img src="{frise_b64}" style="max-width: 100%; max-height: 120px; object-fit: contain;" alt="Course d'orientation, Trail, VTT, Raid Multisports"/>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #990d0d 0%, #7a0909 100%);
        color: #ffffff;
        border-radius: 10px;
        padding: 18px 14px;
        margin-top: 22px;
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
        gap: 12px;
        text-align: center;
        box-shadow: 0 3px 10px rgba(153, 13, 13, 0.2);
    ">
        <div>
            <div style="font-size: 30px; margin-bottom: 4px;">🧭</div>
            <div style="font-size: 12px; font-weight: 800; letter-spacing: 0.8px;">COURSE D'ORIENTATION</div>
        </div>
        <div>
            <div style="font-size: 30px; margin-bottom: 4px;">🏃‍♂️</div>
            <div style="font-size: 12px; font-weight: 800; letter-spacing: 0.8px;">TRAIL</div>
        </div>
        <div>
            <div style="font-size: 30px; margin-bottom: 4px;">🚵‍♂️</div>
            <div style="font-size: 12px; font-weight: 800; letter-spacing: 0.8px;">VTT</div>
        </div>
        <div>
            <div style="font-size: 30px; margin-bottom: 4px;">🛶</div>
            <div style="font-size: 12px; font-weight: 800; letter-spacing: 0.8px;">RAID MULTISPORTS</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
