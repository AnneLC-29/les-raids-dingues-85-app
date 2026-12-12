import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
import numpy as np
import re
import html
import urllib.parse
import calendar
import requests
from datetime import datetime, date
import plotly.express as px
import plotly.graph_objects as go

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="Raids Dingues 85 - Suivi Courses",
    page_icon="🏃",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- DICTIONNAIRE DES DÉPARTEMENTS FRANÇAIS ---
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

# --- CHARGEMENT GEOJSON DÉPARTEMENTS (API OFFICIELLE + MIROIRS) ---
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

# --- FONCTIONS UTILITAIRES ---
def normalize_course_key(name):
    if pd.isna(name):
        return ""
    s = str(name).strip().lower()
    s = re.sub(r'\s+', ' ', s)
    return s

def parse_french_date(val):
    if pd.isna(val):
        return pd.NaT
    s = str(val).strip()
    if not s or s.lower() in ['nan', 'none', 'nat']:
        return pd.NaT
    # Gestion des dates multiples (ex: "27 & 28/03/2027", "16-17/01/2027", "15-18/07/2027")
    m = re.search(r'(\d{1,2})\s*(?:&|-|et|au)\s*(\d{1,2})/(\d{1,2})/(\d{4})', s, flags=re.IGNORECASE)
    if m:
        d1, d2, mo, yr = m.groups()
        try:
            return pd.Timestamp(year=int(yr), month=int(mo), day=int(d1))
        except Exception:
            pass
    # Date standard JJ/MM/AAAA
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
            # Recherche entre parenthèses ex: (85) ou (2A)
            m = re.search(r'\(([0-9]{2,3}|2[ABab])\)', val)
            if m:
                code = m.group(1).upper()
                return code.zfill(2) if code.isdigit() and len(code) == 1 else code
            # Recherche au début ex: "85 - VENDEE"
            m2 = re.match(r'^([0-9]{2,3}|2[ABab])\b', val)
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

# --- CONNEXION GOOGLE SHEETS ---
conn = st.connection("gsheets", type=GSheetsConnection)

@st.cache_data(ttl=120)
def load_all_data():
    dfs_courses = []
    for sheet_name, default_year in [("BDD 2026", "2026"), ("BDD 2027", "2027")]:
        try:
            df_tmp = conn.read(worksheet=sheet_name, ttl=0)
            if df_tmp is not None and not df_tmp.empty:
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
                    elif 'affiche' in cl or 'image' in cl or 'poster' in cl:
                        col_map[c] = 'Affiche'
                df_tmp = df_tmp.rename(columns=col_map)
                if 'Nom de la course' in df_tmp.columns:
                    df_tmp = df_tmp[df_tmp['Nom de la course'].notna()].copy()
                    df_tmp = df_tmp[~df_tmp['Nom de la course'].astype(str).str.strip().isin(['', '#N/A', 'nan'])].copy()
                    df_tmp['Source_Sheet'] = sheet_name
                    df_tmp['Annee_Sheet'] = default_year
                    dfs_courses.append(df_tmp)
        except Exception:
            pass

    if dfs_courses:
        df_c = pd.concat(dfs_courses, ignore_index=True)
    else:
        df_c = pd.DataFrame(columns=['Date', 'Nom de la course', 'Catégorie', 'Lieu', 'Département', 'Détail', 'Date inscription', 'Lien', 'Lien Web'])

    for req_col in ['Date', 'Nom de la course', 'Catégorie', 'Lieu', 'Département', 'Détail', 'Date inscription', 'Lien', 'Lien Web', 'Affiche']:
        if req_col not in df_c.columns:
            df_c[req_col] = ""

    df_c['Date_dt'] = df_c['Date'].apply(parse_french_date)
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

    df_p['Date_dt'] = df_p['Date'].apply(parse_french_date)
    df_p['Annee'] = df_p['Date_dt'].dt.year.fillna(2026).astype(int).astype(str)
    df_p['Course_Key'] = df_p['Nom_Course'].apply(normalize_course_key)
    df_p['Km_Calc'] = df_p['Distance'].apply(parse_km_from_distance)

    # Chargement MEMBRES (concaténation des adhérents 2026 + 2027 sans doublons)
    membres_dict = {}  # clé normalisée (minuscules) -> affichage propre

    def ajouter_membre(nom_brut):
        s = re.sub(r'\s+', ' ', str(nom_brut).strip())
        if not s or s.lower() in ['nan', 'none', '#n/a', 'course non trouvée', 'nom', 'prénom', 'prenom']:
            return
        cle = s.lower()
        if cle not in membres_dict:
            membres_dict[cle] = s

    for sheet_m in ["MEMBRES", "Adhérents 2026", "Adhérents 2027", "MEMBRES 2026", "MEMBRES 2027", "2026", "2027"]:
        try:
            df_m = conn.read(worksheet=sheet_m, ttl=0)
            if df_m is None or df_m.empty:
                continue

            # Cas 1 : onglet dédié aux membres / adhérents
            if "membre" in sheet_m.lower() or "adh" in sheet_m.lower():
                col_nom = next((c for c in df_m.columns if str(c).strip().lower() in ["nom", "nom_membre", "adhérent", "adherent"]), None)
                col_prenom = next((c for c in df_m.columns if str(c).strip().lower() in ["prénom", "prenom"]), None)
                if col_nom and col_prenom:
                    for _, r_m in df_m.iterrows():
                        n_val = str(r_m[col_nom]).strip() if pd.notna(r_m[col_nom]) else ""
                        p_val = str(r_m[col_prenom]).strip() if pd.notna(r_m[col_prenom]) else ""
                        ajouter_membre(f"{n_val} {p_val}")
                else:
                    # Lit toutes les colonnes contenant des noms (ex: col A = 2026, col B = 2027)
                    for col_m in df_m.columns:
                        for val in df_m[col_m].dropna():
                            ajouter_membre(val)

            # Cas 2 : colonne adhérents/membres présente dans les onglets 2026 ou 2027
            else:
                for col_m in df_m.columns:
                    cl = str(col_m).strip().lower()
                    if any(k in cl for k in ["adhérent", "adherent", "membre"]):
                        for val in df_m[col_m].dropna():
                            ajouter_membre(val)
        except Exception:
            continue

    # Complément avec les participations déjà enregistrées pour n'oublier personne
    for val in df_p['Nom_Membre'].dropna():
        ajouter_membre(val)

    membres = sorted(membres_dict.values(), key=lambda x: x.lower())))

    return df_c, df_p, df_p_raw, membres

df_courses_all, df_participations_all, df_participations_raw, liste_membres = load_all_data()

# --- EN-TÊTE & FILTRE SAISON ---
col_head1, col_head2 = st.columns([3, 1])
with col_head1:
    st.title("🏃 Raids Dingues 85 — Suivi des Courses")
with col_head2:
    annees_dispo = sorted(df_courses_all['Annee'].unique().tolist())
    options_saison = ["Toutes (2026 & 2027)"] + annees_dispo
    choix_saison = st.selectbox("📅 Saison affichée :", options_saison, index=0)

if choix_saison == "Toutes (2026 & 2027)":
    df_courses = df_courses_all.copy()
    df_participations = df_participations_all.copy()
    titre_annees = "2026 & 2027"
else:
    df_courses = df_courses_all[df_courses_all['Annee'] == choix_saison].copy()
    df_participations = df_participations_all[df_participations_all['Annee'] == choix_saison].copy()
    titre_annees = choix_saison

# --- NAVIGATION PAR ONGLETS (OPTIMISÉE MOBILE & USAGE CLUB) ---
tab_agenda, tab_fiche, tab_cal, tab_carte, tab_membre, tab_classement, tab_stats_glob, tab_ajout = st.tabs([
    "🏃 Agenda Club",
    "📋 Fiche Course",
    "📅 Calendrier",
    "🗺️ Carte",
    "👤 Fiche Membre",
    "🏆 Classement Km",
    "📊 Stats",
    "➕ Proposer une course"
])

# ==============================================================================
# TAB 1 : AGENDA CLUB (PROCHAINES COURSES AVEC PARTICIPANTS REGROUPÉS PAR DISTANCE)
# ==============================================================================
with tab_agenda:
    st.subheader(f"🏃 Prochaines sorties au programme ({titre_annees})")
    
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
        st.info("Aucune course à venir avec des membres annoncés pour le moment. Utilise l'onglet **Fiche Course** !")
    else:
        df_agenda = pd.DataFrame(agenda_rows).sort_values(by=["Date_obj", "Nom de la course"], ascending=[True, True]).reset_index(drop=True)
        
        col_ag1, col_ag2, col_ag3 = st.columns(3)
        with col_ag1:
            st.metric("🏁 Prochaines courses avec RD", len(df_agenda))
        with col_ag2:
            st.metric("👥 Total dossards engagés", int(df_agenda["Inscrits RD"].sum()))
        with col_ag3:
            prochaine = df_agenda.iloc[0]
            j_proch = int(prochaine['Echeance_j'])
            txt_proch = "🔥 Aujourd'hui !" if j_proch == 0 else ("⚡ Demain" if j_proch == 1 else f"Dans {j_proch} j")
            st.metric("Prochain départ", txt_proch, prochaine['Nom de la course'])

        table_html = """
        <style>
            .agenda-table { width: 100%; border-collapse: collapse; font-size: 14px; background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
            .agenda-table th { background-color: #f8fafc; color: #475569; font-weight: 600; text-align: left; padding: 12px 14px; border-bottom: 2px solid #e2e8f0; white-space: nowrap; }
            .agenda-table td { padding: 12px 14px; border-bottom: 1px solid #f1f5f9; vertical-align: top; color: #1e293b; }
            .agenda-table tr:hover td { background-color: #f8fafc; }
            .badge-j { display: inline-block; padding: 3px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; background-color: #eff6ff; color: #1d4ed8; white-space: nowrap; }
            .badge-urgent { background-color: #fef2f2; color: #dc2626; }
            .badge-count { display: inline-block; padding: 2px 9px; border-radius: 12px; font-weight: 700; font-size: 13px; background-color: #f1f5f9; color: #0f172a; }
            .btn-jyvais { display: inline-block; padding: 5px 10px; border-radius: 6px; background-color: #eff6ff; color: #1d4ed8 !important; text-decoration: none !important; font-weight: 600; font-size: 13px; white-space: nowrap; border: 1px solid #bfdbfe; }
            .btn-jyvais:hover { background-color: #dbeafe; }
        </style>
        <div style="overflow-x: auto;">
        <table class="agenda-table">
            <thead>
                <tr>
                    <th>Date</th>
                    <th>Échéance</th>
                    <th>Course &amp; Lieu</th>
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
                    <td style="white-space: nowrap; font-weight: 500;">{row_ag['Date_str']}</td>
                    <td><span class="{badge_cls}">{badge_txt}</span></td>
                    <td>
                        <div style="font-weight: 600; color: #0f172a;">{course_esc}</div>
                        <div style="font-size: 12px; color: #64748b; margin-top: 2px;">📍 {lieu_esc}</div>
                    </td>
                    <td style="font-size: 13px; color: #475569; white-space: nowrap;">{disc_esc}</td>
                    <td style="text-align: center;"><span class="badge-count">{row_ag['Inscrits RD']}</span></td>
                    <td style="line-height: 1.45; min-width: 260px;">{row_ag['Participants_HTML']}</td>
                    <td style="text-align: center;"><a class="btn-jyvais" href="{row_ag['Action_URL']}" target="_self">🙋‍♂️ J'y vais</a></td>
                </tr>
            """

        table_html += """
            </tbody>
        </table>
        </div>
        """
        table_html_clean = "\n".join(line.strip() for line in table_html.splitlines() if line.strip())
        st.markdown(table_html_clean, unsafe_allow_html=True)

        st.divider()

        st.markdown("#### ⚡ Déclarer ma participation sans changer d'onglet")
        with st.expander("👉 Clique ici pour ajouter ta présence à l'une de ces sorties", expanded=False):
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
                st.cache_data.clear()
                st.success(f"Merci {membre_ag_choisi} ! Ta participation à **{infos_c['Nom de la course']}** a été ajoutée au suivi du club.")
                st.rerun()

# ==============================================================================
# TAB 2 : FICHE COURSE & PARTICIPATION
# ==============================================================================
with tab_fiche:
    st.subheader(f"📋 Consulter une course & s'inscrire au suivi ({titre_annees})")
    
    courses_triees = df_courses.sort_values(by=['Date_dt', 'Nom de la course'], na_position='last').reset_index(drop=True)
    liste_labels = courses_triees['Label_Unique'].tolist()

    if not liste_labels:
        st.warning("Aucune course disponible pour cette sélection.")
    else:
        default_idx = 0
        query_course = st.query_params.get("course", "")
        if query_course and query_course in liste_labels:
            default_idx = liste_labels.index(query_course)

        col_f_search1, col_f_search2 = st.columns([2, 1])
        with col_f_search1:
            selected_label = st.selectbox("🔎 Choisis une course :", liste_labels, index=default_idx)
        with col_f_search2:
            filtre_dept = st.selectbox(
                "Filtrer par département :", 
                ["Tous"] + sorted(courses_triees['Dept_Code'].dropna().unique().tolist())
            )
            if filtre_dept != "Tous":
                sub_labels = courses_triees[courses_triees['Dept_Code'] == filtre_dept]['Label_Unique'].tolist()
                if sub_labels:
                    selected_label = st.selectbox("Courses filtrées :", sub_labels)

        course_info = courses_triees[courses_triees['Label_Unique'] == selected_label].iloc[0]

        col_det1, col_det2 = st.columns([2, 1])
        with col_det1:
            st.markdown(f"### 🏁 {course_info['Nom de la course']}")
            st.markdown(f"**📅 Date :** {course_info['Date']}  |  **📍 Lieu :** {course_info['Lieu']}")
            st.markdown(f"**🏷️ Discipline :** {course_info['Catégorie']}  |  **📏 Distances / Détails :** {course_info['Détail'] if str(course_info['Détail']).strip() else 'Non précisé'}")
            
            date_inscr_val = str(course_info.get('Date inscription', '')).strip()
            if date_inscr_val and date_inscr_val.lower() not in ['nan', 'none', '0']:
                st.markdown(f"**🗓️ Ouverture / Infos inscriptions :** {date_inscr_val}")

            url_c, statut_c = get_lien_info_row(course_info)
            if statut_c == "url":
                st.link_button("🌐 Accéder au site / inscriptions organisateur", url_c)
            elif statut_c == "complet":
                st.error("🛑 Course affichée COMPLET chez l'organisateur.")
            elif statut_c == "clos":
                st.warning("🔒 Inscriptions closes.")

        with col_det2:
            affiche_url = str(course_info.get('Affiche', '')).strip()
            if affiche_url.startswith('http://') or affiche_url.startswith('https://'):
                st.image(affiche_url, caption="Affiche de l'épreuve", use_container_width=True)

        st.divider()

        inscrits_course = df_participations_all[
            (df_participations_all['Course_Key'] == course_info['Course_Key']) &
            (df_participations_all['Annee'] == course_info['Annee'])
        ].copy()

        st.markdown(f"#### 👥 Membres Raids Dingues annoncés ({len(inscrits_course)})")
        if inscrits_course.empty:
            st.info("Aucun membre annoncé sur cette course pour le moment. Sois le premier à t'inscrire ci-dessous !")
        else:
            st.dataframe(
                inscrits_course[['Nom_Membre', 'Distance', 'Statut', 'Resultat']],
                hide_index=True,
                use_container_width=True
            )

        st.markdown("#### 🙋‍♂️ J'y vais ! (Ajouter ma participation au suivi)")
        with st.form("form_participation_fiche", clear_on_submit=True):
            col_p1, col_p2, col_p3 = st.columns([1.5, 1, 1])
            with col_p1:
                membre_p = st.selectbox("Membre :", liste_membres) if liste_membres else st.text_input("Prénom et Nom :")
            with col_p2:
                dist_p = st.text_input("Distance (ex : 15 km, 42 km, x) :", value="x")
            with col_p3:
                statut_p = st.selectbox("Statut :", ["Inscrit", "Intéressé", "Finisher", "Bénévole"])
            
            res_p = st.text_input("Résultat / Chrono / Commentaire (optionnel) :")
            submit_p = st.form_submit_button("✅ Enregistrer ma participation", use_container_width=True)

            if submit_p and membre_p:
                new_row_p = pd.DataFrame([{
                    "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "Date": str(course_info['Date']),
                    "Lieu": str(course_info['Lieu']),
                    "Nom_Membre": str(membre_p),
                    "Nom_Course": str(course_info['Nom de la course']),
                    "Distance": str(dist_p),
                    "Statut": str(statut_p),
                    "Resultat": str(res_p)
                }])
                df_upd_p = pd.concat([df_participations_raw, new_row_p], ignore_index=True)
                cols_drop = [c for c in ['Km_Calc', 'Course_Key', 'Date_dt', 'Annee'] if c in df_upd_p.columns]
                if cols_drop:
                    df_upd_p = df_upd_p.drop(columns=cols_drop)
                conn.update(worksheet="PARTICIPATIONS", data=df_upd_p)
                st.cache_data.clear()
                st.success(f"Participation enregistrée pour **{membre_p}** sur **{course_info['Nom de la course']}** !")
                st.rerun()

# ==============================================================================
# TAB 3 : CALENDRIER MENSUEL
# ==============================================================================
with tab_cal:
    st.subheader(f"📅 Calendrier Mensuel des Courses ({titre_annees})")
    
    mois_noms = [
        "01 - Janvier", "02 - Février", "03 - Mars", "04 - Avril",
        "05 - Mai", "06 - Juin", "07 - Juillet", "08 - Août",
        "09 - Septembre", "10 - Octobre", "11 - Novembre", "12 - Décembre"
    ]
    col_c1, col_c2 = st.columns([1, 1])
    with col_c1:
        mois_choisi = st.selectbox("Mois :", mois_noms, index=datetime.now().month - 1)
    with col_c2:
        type_cal = st.selectbox("Discipline :", ["Toutes"] + sorted(df_courses['Catégorie'].unique().tolist()))

    num_mois = int(mois_choisi.split(" - ")[0])
    df_cal = df_courses[df_courses['Date_dt'].dt.month == num_mois].copy()
    if type_cal != "Toutes":
        df_cal = df_cal[df_cal['Catégorie'] == type_cal]

    df_cal = df_cal.sort_values(by=['Date_dt', 'Nom de la course'])

    if df_cal.empty:
        st.info("Aucune course répertoriée pour ce mois et ce filtre.")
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
                "Distances / Détails": r['Détail'],
                "Inscrits RD": nb_ins
            })
        st.dataframe(pd.DataFrame(cal_display), hide_index=True, use_container_width=True)

# ==============================================================================
# TAB 4 : CARTE DES COURSES (PAR DÉPARTEMENT)
# ==============================================================================
with tab_carte:
    st.subheader(f"🗺️ Répartition géographique des courses ({titre_annees})")
    
    df_map_depts = df_courses['Dept_Code'].dropna().value_counts().reset_index()
    df_map_depts.columns = ['Code_Dept', 'Nombre de courses']
    df_map_depts['Département'] = df_map_depts['Code_Dept'].apply(lambda c: f"{c} - {DEPTS_NAMES.get(c, 'Inconnu')}")

    if df_map_depts.empty:
        st.info("Aucun département exploitable sur cette sélection.")
    else:
        col_m1, col_m2 = st.columns([1.2, 1.8])
        with col_m1:
            st.dataframe(df_map_depts[['Département', 'Nombre de courses']], hide_index=True, use_container_width=True)
        with col_m2:
            try:
                geojson_fr = load_geojson_depts()
                fig_map = px.choropleth(
                    df_map_depts,
                    geojson=geojson_fr,
                    locations='Code_Dept',
                    featureidkey='properties.code',
                    color='Nombre de courses',
                    hover_name='Département',
                    color_continuous_scale='Blues',
                    title=f"Courses par département ({titre_annees})"
                )
                fig_map.update_geos(fitbounds="locations", visible=False)
                fig_map.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0}, height=500)
                st.plotly_chart(fig_map, use_container_width=True)
            except Exception as e:
                st.warning(f"Carte temporairement indisponible : {e}")

# ==============================================================================
# TAB 5 : FICHE MEMBRE
# ==============================================================================
with tab_membre:
    st.subheader("👤 Fiche Individuelle Membre")
    
    membres_actifs = sorted(df_participations_all['Nom_Membre'].dropna().astype(str).str.strip().unique().tolist())
    membres_actifs = [m for m in membres_actifs if m and m.lower() != 'nan']

    if not membres_actifs:
        st.info("Aucune participation enregistrée pour le moment.")
    else:
        membre_sel = st.selectbox("Sélectionne un coureur :", membres_actifs)
        df_m_courses = df_participations_all[df_participations_all['Nom_Membre'].str.strip() == membre_sel].copy()
        df_m_courses = df_m_courses.sort_values(by='Date_dt', ascending=False, na_position='last')

        col_mb1, col_mb2, col_mb3 = st.columns(3)
        with col_mb1:
            st.metric("🏁 Courses engagées", len(df_m_courses))
        with col_mb2:
            st.metric("📏 Km cumulés estimés", f"{df_m_courses['Km_Calc'].sum():.1f} km")
        with col_mb3:
            nb_2027 = len(df_m_courses[df_m_courses['Annee'] == '2027'])
            st.metric("📅 Courses 2027", nb_2027)

        st.dataframe(
            df_m_courses[['Date', 'Nom_Course', 'Lieu', 'Distance', 'Statut', 'Resultat']],
            hide_index=True,
            use_container_width=True
        )

# ==============================================================================
# TAB 6 : CLASSEMENT KILOMÉTRIQUE
# ==============================================================================
with tab_classement:
    st.subheader(f"🏆 Classement Kilométrique & Participations ({titre_annees})")
    
    if df_participations.empty:
        st.info("Aucune participation sur la saison sélectionnée.")
    else:
        df_rank = df_participations.groupby('Nom_Membre', as_index=False).agg(
            Courses=('Nom_Course', 'count'),
            Km_Total=('Km_Calc', 'sum')
        ).sort_values(by=['Km_Total', 'Courses'], ascending=[False, False]).reset_index(drop=True)
        df_rank.index = df_rank.index + 1
        df_rank['Km_Total'] = df_rank['Km_Total'].round(1)
        st.dataframe(df_rank, use_container_width=True)

# ==============================================================================
# TAB 7 : STATISTIQUES GLOBALES (AVEC CARTE DES DÉPARTEMENTS VISITÉS CORRIGÉE)
# ==============================================================================
with tab_stats_glob:
    st.subheader(f"📊 Statistiques Récapitulatives (Événements courus à date — {titre_annees})")
    
    today_dt = pd.Timestamp(datetime.now().date())
    df_part_a_date = df_participations[
        (df_participations['Date_dt'].notna()) &
        (df_participations['Date_dt'] <= today_dt)
    ].copy()

    df_courses_dedup = df_courses[['Course_Key', 'Annee', 'Dept_Code', 'Nom de la course']].drop_duplicates(subset=['Course_Key', 'Annee'])
    df_merged_stats = pd.merge(
        df_part_a_date,
        df_courses_dedup,
        on=['Course_Key', 'Annee'],
        how='left'
    )

    col_s_left, col_s_right = st.columns(2)

    with col_s_left:
        # 1. Nombre de manifestations par mois
        df_ev_uniques = df_merged_stats.drop_duplicates(subset=['Course_Key', 'Annee', 'Date']).copy()
        df_ev_uniques['Mois_Num'] = df_ev_uniques['Date_dt'].dt.month
        mois_fr = {
            1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin",
            7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"
        }
        df_mois_cnt = df_ev_uniques.groupby('Mois_Num', as_index=False).size()
        df_mois_cnt.columns = ['Mois_Num', 'Nombre de manifestations']
        df_mois_cnt = df_mois_cnt.sort_values('Mois_Num')
        df_mois_cnt['Mois'] = df_mois_cnt['Mois_Num'].map(mois_fr)

        col_m_t, col_m_m = st.columns([2, 1])
        with col_m_t:
            st.write("#### 📅 Nombre de manifestations par mois (à date)")
        with col_m_m:
            st.metric("Total événements", len(df_ev_uniques))
        st.dataframe(df_mois_cnt[['Mois', 'Nombre de manifestations']], hide_index=True, use_container_width=True)

        st.write("")

        # 2. Lieu des courses (Départements à date) — Conservation de Code_Dept pour la carte
        df_depts = df_ev_uniques['Dept_Code'].dropna().value_counts().reset_index()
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
        # 3. Participants & Kilomètres par manifestation
        col_p_t, col_p_m1, col_p_m2 = st.columns([2, 1, 1])
        with col_p_t:
            st.write("#### 👥 Participants & Kilomètres par manifestation (à date)")
        with col_p_m1:
            st.metric("Total participants à date", len(df_merged_stats))
        with col_p_m2:
            st.metric("Total km réalisés", f"{df_merged_stats['Km_Calc'].sum():.1f} km")

        if not df_merged_stats.empty:
            df_manif_stats = df_merged_stats.groupby('Nom_Course', as_index=False).agg(
                **{
                    'Nombre de participants': ('Nom_Membre', 'count'),
                    'Km réalisés (Finishers)': ('Km_Calc', 'sum')
                }
            ).rename(columns={'Nom_Course': 'Manifestation'})
            df_manif_stats = df_manif_stats.sort_values(by=['Nombre de participants', 'Km réalisés (Finishers)'], ascending=[False, False])
            df_manif_stats['Km réalisés (Finishers)'] = df_manif_stats['Km réalisés (Finishers)'].apply(lambda x: f"{x:.1f} km")
            st.dataframe(df_manif_stats, hide_index=True, use_container_width=True)

        st.write("")

        # 4. Carte des départements visités
        st.write("#### 🗺️ Carte des départements visités")
        if df_depts.empty:
            st.info("Aucun département visité à date sur cette sélection.")
        else:
            try:
                geojson_depts = load_geojson_depts()
                df_carte_visites = df_depts.copy()
                df_carte_visites['Statut'] = 'Visité'
                fig_visites = px.choropleth(
                    df_carte_visites,
                    geojson=geojson_depts,
                    locations='Code_Dept',
                    featureidkey='properties.code',
                    color='Nombre de courses',
                    hover_name='Lieu des courses',
                    color_continuous_scale='Blues'
                )
                fig_visites.update_geos(
                    center={"lat": 46.6, "lon": 2.2},
                    projection_scale=5.2,
                    visible=False
                )
                fig_visites.update_layout(
                    margin={"r": 0, "t": 10, "l": 0, "b": 0},
                    height=430,
                    coloraxis_showscale=False
                )
                st.plotly_chart(fig_visites, use_container_width=True)
            except Exception as e:
                st.warning(f"Impossible de charger la carte des départements : {e}")

# ==============================================================================
# TAB 8 : PROPOSER L'AJOUT D'UNE COURSE
# ==============================================================================
with tab_ajout:
    st.subheader("➕ Proposer l'ajout d'une course au calendrier")
    st.caption("Une course manque au programme ? Renseigne ses informations ci-dessous pour l'ajouter directement dans la base du club.")
    
    with st.form("form_ajout_course", clear_on_submit=True):
        col_a1, col_a2 = st.columns([2, 1])
        with col_a1:
            new_nom = st.text_input("Nom de la course * (ex : Trail des Loups)")
        with col_a2:
            new_date_obj = st.date_input("Date de l'épreuve *", format="DD/MM/YYYY")
            
        col_a3, col_a4 = st.columns([1.5, 1])
        with col_a3:
            new_lieu = st.text_input("Ville et département * (ex : CHANTONNAY (85))")
        with col_a4:
            types_dispo = [
                "TRAIL", "COURSE NATURE", "COURSE SUR ROUTE", 
                "COURSE D'ORIENTATION", "RAID NATURE", "TRIATHLON", 
                "BACKYARD", "HYROX", "AUTRE"
            ]
            new_type = st.selectbox("Type de course *", types_dispo)
            
        col_a5, col_a6 = st.columns([1.5, 1])
        with col_a5:
            new_detail = st.text_input("Distances / Détails (ex : 10, 20 ou 35 km)")
        with col_a6:
            new_date_inscr = st.text_input("Ouverture inscriptions / Statut (optionnel)")
            
        new_lien_web = st.text_input("Lien du site officiel ou Klikego / Chrono-Start (optionnel)")
        
        submitted_course = st.form_submit_button("✅ Enregistrer la course dans le calendrier", use_container_width=True)
        
        if submitted_course:
            if not new_nom.strip() or not new_lieu.strip():
                st.error("⚠️ Merci de renseigner au minimum le **Nom** et le **Lieu** de la course.")
            else:
                annee_cible = str(new_date_obj.year)
                onglet_cible = "2027" if annee_cible == "2027" else "2026"
                date_str_fr = new_date_obj.strftime("%d/%m/%Y")
                
                try:
                    df_exist = conn.read(worksheet=onglet_cible, ttl=0)
                    row_dict = {}
                    for c in df_exist.columns:
                        c_low = str(c).strip().lower()
                        if c_low == "date":
                            row_dict[c] = date_str_fr
                        elif "nom" in c_low:
                            row_dict[c] = new_nom.strip()
                        elif "type" in c_low:
                            row_dict[c] = new_type
                        elif "lieu" in c_low:
                            row_dict[c] = new_lieu.strip().upper()
                        elif "détail" in c_low or "detail" in c_low:
                            row_dict[c] = new_detail.strip()
                        elif "inscription" in c_low:
                            row_dict[c] = new_date_inscr.strip()
                        elif "web" in c_low or "url" in c_low:
                            row_dict[c] = new_lien_web.strip()
                        elif c_low == "lien":
                            row_dict[c] = "Lien d'inscription" if new_lien_web.strip() else ""
                        else:
                            row_dict[c] = ""
                            
                    df_updated_c = pd.concat([df_exist, pd.DataFrame([row_dict])], ignore_index=True)
                    conn.update(worksheet=onglet_cible, data=df_updated_c)
                    st.cache_data.clear()
                    st.success(f"🎉 La course **{new_nom.strip()}** ({date_str_fr}) a bien été ajoutée à l'onglet **{onglet_cible}** !")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erreur lors de l'enregistrement dans l'onglet {onglet_cible} : {e}")