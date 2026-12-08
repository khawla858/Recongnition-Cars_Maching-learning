"""
Main Streamlit application - Car Recognition System
TOUT-EN-UN : Sidebars intégrées directement
"""
import streamlit as st
import sys
from pathlib import Path
#from app.config_manager import config_manager  # <-- AJOUTER CET IMPORT


# ============================================
# ⚙️ CONFIGURATION PATH
# ============================================
sys.path.insert(0, str(Path(__file__).parent.parent))

# ============================================
# 🧠 IMPORT DES MODULES
# ============================================
from app.core.state_manager import StateManager

# ============================================
# ⚙️ CONFIGURATION PAGE (DOIT ÊTRE EN PREMIER)
# ============================================

st.set_page_config(
    page_title="Car Recognition System",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================
# 🎨 CSS INTÉGRÉ (optionnel, peut être commenté pour debug)
# ============================================
st.markdown("""
<style>
/* Sidebar styling */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
}

[data-testid="stSidebar"] button {
    margin: 5px 0 !important;
}

/* Card styling */
.metric-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 20px;
    border-radius: 10px;
    color: white;
    text-align: center;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
}
</style>
""", unsafe_allow_html=True)

# ============================================
# 🔐 PAGE D'AUTHENTIFICATION
# ============================================
def show_auth_page():
    """Page de connexion/inscription"""
    from app.auth.login import show_login
    from app.auth.register import show_register
    
    st.markdown("""
    <div style='text-align: center; margin: 40px 0;'>
        <h1 style='font-size: 2.5rem; color: #667eea;'>🚗 Car Recognition AI</h1>
        <p style='color: #64748b; font-size: 1.1rem;'>
            Système intelligent de détection et classification de voitures
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.session_state.get("show_register", False):
        show_register()
        if st.button("← Retour à la connexion"):
            st.session_state.show_register = False
            st.rerun()
    else:
        show_login()

# ============================================
# 👑 SIDEBAR ADMIN (INTÉGRÉE)
# ============================================
def render_admin_sidebar():
    """Sidebar administrateur intégrée"""
    
    with st.sidebar:
        # Header
        st.markdown("""
        <div style='text-align: center; padding: 20px 0; color: white;'>
            <h1 style='margin: 0; font-size: 1.8rem;'>👑 Admin Panel</h1>
            <p style='opacity: 0.9; margin: 5px 0 0 0;'>Dashboard Administrateur</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Récupérer la page actuelle
        current_page = StateManager.get("admin_page", "Adashboard")
        
        # Menu de navigation
        st.subheader("📋 Navigation")
        
        menu_items = [
            ("📊 Dashboard", "Adashboard"),
            ("📈 Rapports", "analytics"),
            ("👥 Gestion Utilisateurs", "user_manager"),  # <-- AJOUTER
            ("🤖 Chatbot", "chatbot_admin"),  # <-- AJOUTER
            ("🔍 Détection", "detection_admin"),  # <-- AJOUTER
            ("🕘 Historique", "history"),
            ("🌐 Paramètres de site", "site_settings"),
        ]
        
        for label, page_id in menu_items:
            is_active = (current_page == page_id)
            
            if st.button(
                label,
                key=f"admin_{page_id}",
                use_container_width=True,
                type="primary" if is_active else "secondary"
            ):
                StateManager.set("admin_page", page_id)
                st.rerun()
        
        st.markdown("---")
        
        # Infos utilisateur
        current_user = StateManager.get("current_user")
        if current_user:
            st.markdown(f"""
            <div style='background: rgba(255,255,255,0.1); padding: 15px; 
                        border-radius: 8px; color: white; text-align: center;'>
                <div style='font-weight: bold; font-size: 1.1em;'>
                    {current_user.get('username', 'Admin')}
                </div>
                <div style='font-size: 0.9em; opacity: 0.8; margin-top: 5px;'>
                    {current_user.get('email', '')}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Bouton déconnexion
        if st.button("🚪 Déconnexion", use_container_width=True, type="secondary"):
            StateManager.logout()
            st.rerun()
# ============================================
# 👤 SIDEBAR USER (INTÉGRÉE)
# ============================================
def render_user_sidebar():
    """Sidebar utilisateur intégrée"""
    
    with st.sidebar:
        # Header
        st.markdown("""
        <div style='text-align: center; padding: 20px 0; color: white;'>
            <h1 style='margin: 0; font-size: 1.8rem;'>🚗 Car Recognition</h1>
            <p style='opacity: 0.9; margin: 5px 0 0 0;'>Système de Détection IA</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Récupérer la page actuelle
        current_page = StateManager.get("user_page", "Home")
        
        # Menu de navigation
        st.subheader("📋 Navigation")
        
        menu_items = [
            ("🏠 Accueil", "Home"),
            ("🔍 Détection", "Detection"),
            ("🤖 Chatbot", "Chatbot"),
            ("⭐ Recommandations", "Recommendations"),
            ("📊 Dashboard", "Dashboard"),
            ("🕘 Historique", "History"),
            ("❓ Aide", "Aide"),
        ]
        
        for label, page_id in menu_items:
            is_active = (current_page == page_id)
            
            if st.button(
                label,
                key=f"user_{page_id}",
                use_container_width=True,
                type="primary" if is_active else "secondary"
            ):
                StateManager.set("user_page", page_id)
                st.rerun()
        
        st.markdown("---")
        
        # Infos utilisateur
        current_user = StateManager.get("current_user")
        if current_user:
            st.markdown(f"""
            <div style='background: rgba(255,255,255,0.1); padding: 15px; 
                        border-radius: 8px; color: white; text-align: center;'>
                <div style='font-weight: bold; font-size: 1.1em;'>
                    {current_user.get('username', 'Utilisateur')}
                </div>
                <div style='font-size: 0.9em; opacity: 0.8; margin-top: 5px;'>
                    {current_user.get('email', '')}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Bouton déconnexion
        if st.button("🚪 Déconnexion", use_container_width=True, type="secondary"):
            StateManager.logout()
            st.rerun()

# ============================================
# 👑 INTERFACE ADMIN
# ============================================
def show_admin_interface():
    """Interface administrateur complète"""
    
    # ✅ Afficher la sidebar EN PREMIER
    render_admin_sidebar()
    
    # Récupérer la page actuelle
    current_page = StateManager.get("admin_page", "Adashboard")
    
    # Afficher le contenu de la page
    try:
        if current_page == "Adashboard":
            from app.admin.Adashboard import show_admin_dashboard
            show_admin_dashboard()
        
        elif current_page == "analytics":
            from app.admin.analytics import show_analytics
            show_analytics()
        
        elif current_page == "user_manager":
            from app.admin.user_manager import show_user_manager
            show_user_manager()
        
        elif current_page == "history":
            from app.admin.historyA import show_history
            show_history()
        
        elif current_page == "Detection":
            from app.user.detection import show_detection
            show_detection()
        elif current_page == "Chatbot":
            from app.user.chatbot import show_chatbot
            show_chatbot()
        
        elif current_page == "site_settings":
            from app.admin.site_settings import show_site_settings
            show_site_settings()
        
        else:
            st.error(f"❌ Page non trouvée : {current_page}")
    
    except ImportError as e:
        st.error(f"❌ Erreur d'import : {e}")
        st.info(f"Vérifiez que le fichier `app/admin/{current_page}.py` existe")
    
    except Exception as e:
        st.error(f"❌ Erreur lors du chargement de la page : {e}")
        with st.expander("🐛 Détails de l'erreur"):
            st.code(str(e))

# ============================================
# 👤 INTERFACE USER
# ============================================
def show_user_interface():
    """Interface utilisateur complète"""
    
    # ✅ Afficher la sidebar EN PREMIER
    render_user_sidebar()
    
    # Récupérer la page actuelle
    current_page = StateManager.get("user_page", "Home")
    
    # Afficher le contenu de la page
    try:
        if current_page == "Home":
            from app.user.home import show_home
            show_home()
        
        elif current_page == "Detection":
            from app.user.detection import show_detection
            show_detection()
        
        elif current_page == "Chatbot":
            from app.user.chatbot import show_chatbot
            show_chatbot()
        
        elif current_page == "Recommendations":
            from app.user.recommendations import show_recommendations
            show_recommendations()
        
        elif current_page == "Dashboard":
            from app.user.dashboard import show_dashboard
            show_dashboard()
        
        elif current_page == "History":
            from app.user.history import show_history
            show_history()
        
        elif current_page == "Aide":
            from app.user.help import show_help
            show_help()
        
        else:
            st.error(f"❌ Page non trouvée : {current_page}")
    
    except ImportError as e:
        st.error(f"❌ Erreur d'import : {e}")
        st.info(f"Vérifiez que le fichier `app/user/{current_page}.py` existe")
    
    except Exception as e:
        st.error(f"❌ Erreur lors du chargement de la page : {e}")
        with st.expander("🐛 Détails de l'erreur"):
            st.code(str(e))

# ============================================
# 🧭 ROUTEUR PRINCIPAL
# ============================================
def main():
    """Point d'entrée principal de l'application"""
    
    # Initialiser l'état
    StateManager.init_defaults(force=False)
    
    # Router selon l'état de connexion
    if not StateManager.get("user_connected", False):
        # Non connecté → Page d'authentification
        show_auth_page()
    
    else:
        # Connecté → Interface selon le rôle
        if StateManager.get("is_admin", False):
            show_admin_interface()
        else:
            show_user_interface()

# ============================================
# 🚀 POINT D'ENTRÉE
# ============================================
if __name__ == "__main__":
    main()