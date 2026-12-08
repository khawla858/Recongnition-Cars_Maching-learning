"""
Historique complet - Administration
Version simplifiée utilisant DatabaseManager
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from app.database import DatabaseManager

def apply_history_styles():
    """Styles CSS pour la page historique"""
    st.markdown("""
    <style>
    .history-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 1.5rem;
    }
    .stat-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #4F46E5;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 0.5rem;
    }
    .badge-user {
        background: #DBEAFE;
        color: #1E40AF;
        padding: 0.2rem 0.6rem;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    .badge-admin {
        background: #FEF3C7;
        color: #92400E;
        padding: 0.2rem 0.6rem;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    </style>
    """, unsafe_allow_html=True)

def show_history():
    """Page d'historique admin avec tous les utilisateurs"""
    
    # Appliquer les styles
    apply_history_styles()
    
    # Header
    st.markdown("""
        <div class="history-header">
            <h2 style="margin: 0;">📜 Historique Complet</h2>
            <p style="margin: 0; opacity: 0.9;">Administration de tous les historiques utilisateurs</p>
        </div>
    """, unsafe_allow_html=True)
    
    db = DatabaseManager()
    
    # ============================================
    # SECTION 1: FILTRES AVANCÉS
    # ============================================
    with st.expander("🔍 **Filtres avancés**", expanded=True):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Sélection d'utilisateur
            users = db.get_all_users()
            user_options = ["Tous les utilisateurs"] + [
                f"{user['username']} ({'Admin' if user['is_admin'] else 'User'})" 
                for user in users
            ]
            
            selected_user = st.selectbox(
                "Utilisateur",
                user_options,
                help="Filtrer par utilisateur spécifique"
            )
            
            # Récupérer l'ID utilisateur si sélectionné
            user_id = None
            if selected_user != "Tous les utilisateurs":
                for user in users:
                    if f"{user['username']} ({'Admin' if user['is_admin'] else 'User'})" == selected_user:
                        user_id = user['id']
                        break
        
        with col2:
            # Période
            period = st.selectbox(
                "Période",
                ["Tous", "Aujourd'hui", "7 derniers jours", "30 derniers jours", "Personnalisée"],
                help="Période de l'historique"
            )
            
            # Dates personnalisées
            start_date = None
            end_date = None
            
            if period == "Personnalisée":
                col_date1, col_date2 = st.columns(2)
                with col_date1:
                    start_date = st.date_input("Début", datetime.now() - timedelta(days=30))
                with col_date2:
                    end_date = st.date_input("Fin", datetime.now())
            elif period == "Aujourd'hui":
                start_date = datetime.now().date()
                end_date = datetime.now().date()
            elif period == "7 derniers jours":
                start_date = datetime.now().date() - timedelta(days=7)
                end_date = datetime.now().date()
            elif period == "30 derniers jours":
                start_date = datetime.now().date() - timedelta(days=30)
                end_date = datetime.now().date()
        
        with col3:
            # Limite de résultats
            limit_results = st.number_input(
                "Résultats max par section",
                min_value=10,
                max_value=1000,
                value=100,
                help="Nombre maximum de résultats à afficher"
            )
    
    # ============================================
    # SECTION 2: CHARGER LES DONNÉES
    # ============================================
    
    # Charger les détections
    detections = db.get_all_detections_with_users(
        limit=limit_results,
        user_id=user_id,
        start_date=start_date,
        end_date=end_date
    )
    
    # Charger les chats
    chats = db.get_all_chats_with_users(
        limit=limit_results,
        user_id=user_id,
        start_date=start_date,
        end_date=end_date
    )
    
    # ============================================
    # SECTION 3: STATISTIQUES GLOBALES
    # ============================================
    st.subheader("📊 Statistiques globales")
    
    # Calculer les stats
    total_detections = len(detections)
    total_chats = len(chats)
    
    # Utilisateurs uniques
    detection_users = set([d['username'] for d in detections if d['username']])
    chat_users = set([c['username'] for c in chats if c['username']])
    all_users = detection_users.union(chat_users)
    total_users = len(all_users)
    
    # Confiance moyenne des détections
    if detections:
        avg_detection_confidence = sum([d.get('avg_confidence', 0) or 0 for d in detections]) / total_detections
    else:
        avg_detection_confidence = 0
    
    # Temps de réponse moyen des chats
    if chats:
        avg_chat_response = sum([c.get('response_time', 0) or 0 for c in chats]) / total_chats
    else:
        avg_chat_response = 0
    
    # Afficher les métriques
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("🚗 Détections", total_detections)
    
    with col2:
        st.metric("💬 Messages chat", total_chats)
    
    with col3:
        st.metric("👥 Utilisateurs actifs", total_users)
    
    with col4:
        st.metric("🎯 Confiance moyenne", f"{avg_detection_confidence:.1%}")
    
    with col5:
        st.metric("⏱️ Temps réponse moyen", f"{avg_chat_response:.2f}s")
    
    # ============================================
    # SECTION 4: ONGLETS
    # ============================================
    tab1, tab2 = st.tabs(["🚗 Détections", "💬 Conversations"])
    
    # Onglet 1: Détections
    with tab1:
        if detections:
            # Créer DataFrame
            df_detections = pd.DataFrame(detections)
            
            # Renommer et formater les colonnes
            if not df_detections.empty:
                df_detections['created_at'] = pd.to_datetime(df_detections['created_at']).dt.strftime('%d/%m/%Y %H:%M')
                
                # Ajouter badge role
                df_detections['role_badge'] = df_detections['is_admin'].apply(
                    lambda x: '<span class="badge-admin">Admin</span>' if x else '<span class="badge-user">User</span>'
                )
                
                # Sélectionner et renommer les colonnes à afficher
                columns_to_show = [
                    'created_at', 'username', 'role_badge', 
                    'predicted_brand', 'predicted_model',
                    'avg_confidence', 'bbox_confidence', 'processing_time',
                    'original_filename'
                ]
                
                # Filtrer les colonnes existantes
                available_columns = [col for col in columns_to_show if col in df_detections.columns]
                
                # Créer un DataFrame avec les bonnes colonnes
                display_df = df_detections[available_columns].copy()
                
                # Renommer les colonnes pour l'affichage
                display_df.columns = [
                    'Date', 'Utilisateur', 'Rôle', 
                    'Marque', 'Modèle',
                    'Confiance moyenne', 'Confiance détection', 'Temps traitement',
                    'Fichier'
                ]
                
                # Formater les pourcentages
                if 'Confiance moyenne' in display_df.columns:
                    display_df['Confiance moyenne'] = (display_df['Confiance moyenne'] * 100).round(1).astype(str) + '%'
                
                if 'Confiance détection' in display_df.columns:
                    display_df['Confiance détection'] = (display_df['Confiance détection'] * 100).round(1).astype(str) + '%'
                
                # Afficher le tableau
                st.dataframe(
                    display_df,
                    use_container_width=True,
                    hide_index=True,
                    height=400
                )
                
                # Export CSV
                if st.button("📥 Exporter en CSV", key="export_detections"):
                    csv = display_df.to_csv(index=False)
                    st.download_button(
                        label="💾 Télécharger CSV",
                        data=csv,
                        file_name=f"detections_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv",
                        key="download_detections"
                    )
        else:
            st.info("📭 Aucune détection trouvée pour les critères sélectionnés.")
    
    # Onglet 2: Conversations
    with tab2:
        if chats:
            # Créer DataFrame
            df_chats = pd.DataFrame(chats)
            
            if not df_chats.empty:
                # Formater les colonnes
                df_chats['created_at'] = pd.to_datetime(df_chats['created_at']).dt.strftime('%d/%m/%Y %H:%M')
                
                # Tronquer les messages longs
                df_chats['user_message'] = df_chats['user_message'].apply(
                    lambda x: (str(x)[:80] + '...') if len(str(x)) > 80 else str(x)
                )
                df_chats['bot_response'] = df_chats['bot_response'].apply(
                    lambda x: (str(x)[:80] + '...') if len(str(x)) > 80 else str(x)
                )
                
                # Ajouter badge role
                df_chats['role_badge'] = df_chats['is_admin'].apply(
                    lambda x: '<span class="badge-admin">Admin</span>' if x else '<span class="badge-user">User</span>'
                )
                
                # Sélectionner les colonnes à afficher
                columns_to_show = [
                    'created_at', 'username', 'role_badge',
                    'detected_intent', 'user_message', 'bot_response',
                    'response_time'
                ]
                
                # Filtrer les colonnes existantes
                available_columns = [col for col in columns_to_show if col in df_chats.columns]
                
                # Créer DataFrame d'affichage
                display_df = df_chats[available_columns].copy()
                
                # Renommer les colonnes
                display_df.columns = [
                    'Date', 'Utilisateur', 'Rôle',
                    'Intention', 'Question', 'Réponse',
                    'Temps réponse (s)'
                ]
                
                # Formater le temps de réponse
                if 'Temps réponse (s)' in display_df.columns:
                    display_df['Temps réponse (s)'] = display_df['Temps réponse (s)'].round(2)
                
                # Afficher le tableau
                st.dataframe(
                    display_df,
                    use_container_width=True,
                    hide_index=True,
                    height=400
                )
                
                # Export CSV
                if st.button("📥 Exporter en CSV", key="export_chats"):
                    csv = display_df.to_csv(index=False)
                    st.download_button(
                        label="💾 Télécharger CSV",
                        data=csv,
                        file_name=f"chats_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv",
                        key="download_chats"
                    )
        else:
            st.info("📭 Aucune conversation trouvée pour les critères sélectionnés.")
    
    # ============================================
    # SECTION 5: ANALYTICS VISUELS
    # ============================================
    st.subheader("📈 Analytics")
    
    if detections or chats:
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            # Graphique des marques les plus détectées
            if detections:
                df_brands = pd.DataFrame(detections)
                if 'predicted_brand' in df_brands.columns:
                    brand_counts = df_brands['predicted_brand'].value_counts().head(10)
                    
                    if not brand_counts.empty:
                        fig = px.bar(
                            x=brand_counts.index,
                            y=brand_counts.values,
                            title="Top 10 marques détectées",
                            labels={'x': 'Marque', 'y': 'Nombre'},
                            color=brand_counts.values,
                            color_continuous_scale='Viridis'
                        )
                        st.plotly_chart(fig, use_container_width=True)
        
        with col_chart2:
            # Graphique d'activité par heure
            if detections:
                df_time = pd.DataFrame(detections)
                if 'created_at' in df_time.columns:
                    df_time['hour'] = pd.to_datetime(df_time['created_at']).dt.hour
                    hourly_counts = df_time['hour'].value_counts().sort_index()
                    
                    if not hourly_counts.empty:
                        fig = px.line(
                            x=hourly_counts.index,
                            y=hourly_counts.values,
                            title="Activité par heure",
                            labels={'x': 'Heure', 'y': 'Nombre de détections'},
                            markers=True
                        )
                        st.plotly_chart(fig, use_container_width=True)
    
    # ============================================
    # SECTION 6: ACTIONS ADMIN
    # ============================================
    st.markdown("---")
    st.subheader("🔧 Actions administratives")
    
    col_action1, col_action2 = st.columns(2)
    
    with col_action1:
        if st.button("🗑️ Vider l'historique (TEST)", type="secondary"):
            st.warning("⚠️ Cette action supprimera TOUTES les données. Utilisez uniquement pour les tests.")
            
            if st.checkbox("Je confirme vouloir supprimer toutes les données"):
                try:
                    # Supprimer dans l'ordre (pour éviter les contraintes de clés étrangères)
                    conn = db._get_connection()
                    cursor = conn.cursor()
                    
                    cursor.execute("DELETE FROM detection_details")
                    cursor.execute("DELETE FROM detections")
                    cursor.execute("DELETE FROM chat_history")
                    
                    conn.commit()
                    conn.close()
                    
                    st.success("✅ Historique vidé avec succès")
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"❌ Erreur: {e}")
    
    with col_action2:
        if st.button("🔄 Rafraîchir la page"):
            st.rerun()


if __name__ == "__main__":
    show_history()