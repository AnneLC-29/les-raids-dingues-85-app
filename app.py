# --- TAB 2 : FICHE COURSE & PARTICIPATION ---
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
                        st.image(img_source, width=320)
                        with st.expander("🔍 Agrandir l'affiche"):
                            st.image(img_source, use_container_width=True)
                    except Exception:
                        st.caption("⚠️ Impossible de charger l'affiche de l'événement.")
