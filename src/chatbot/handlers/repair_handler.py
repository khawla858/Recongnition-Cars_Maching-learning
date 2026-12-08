"""
Handler for repair diagnosis intent
"""
from typing import Dict, Optional, Any
from pathlib import Path
from src.chatbot.base_handler import BaseIntentHandler
from src.chatbot.repair_engine import RepairEngine
from src.chatbot.nlp_patterns import NLPPatterns
from src.chatbot.semantic_understanding import SemanticUnderstanding


class RepairHandler(BaseIntentHandler):
    """Handle repair diagnosis requests"""
    
    def __init__(self, context: Optional[Dict[str, Any]] = None):
        super().__init__(context)
        self.repair_engine = RepairEngine()
        self.nlp_patterns = NLPPatterns()
        self.semantic_understanding = SemanticUnderstanding()
    
    def can_handle(self, intent: str, entities: Dict[str, list], 
                   user_message: str) -> bool:
        """Check if intent is repair_diagnosis"""
        return intent == "repair_diagnosis"
    
    def handle(self, intent: str, entities: Dict[str, list], 
               user_message: str, image_path: Optional[Path] = None) -> Dict[str, Any]:
        """Generate repair diagnosis response"""
        # Detect language from user message
        language = self.nlp_patterns.detect_language(user_message)
        
        # Multilingual messages
        messages = {
            "fr": {
                "ask_details": """Je comprends que vous avez un problème avec votre voiture. Pouvez-vous me donner plus de détails sur les symptômes ? Par exemple :
• La voiture ne démarre pas
• Les freins font du bruit
• La voiture surchauffe
• Des voyants s'allument

Avec ces informations, je pourrai mieux vous aider !""",
                "ask_symptoms": """Je peux vous aider à diagnostiquer le problème. Pouvez-vous me décrire les symptômes que vous observez ? 
Par exemple : la voiture ne démarre pas, les freins grincent, un voyant s'allume, etc."""
            },
            "en": {
                "ask_details": """I understand you have a problem with your car. Can you give me more details about the symptoms? For example:
• The car won't start
• The brakes make noise
• The car overheats
• Warning lights come on

With this information, I can help you better!""",
                "ask_symptoms": """I can help you diagnose the problem. Can you describe the symptoms you're observing?
For example: the car won't start, the brakes squeak, a warning light comes on, etc."""
            }
        }
        msg = messages[language]
        
        # SEMANTIC UNDERSTANDING: Extract issues using semantic similarity
        # Understands any formulation naturally, not just keywords
        semantic_issues, semantic_confidence = self.semantic_understanding.understands_repair_issue(user_message)
        
        # Also use traditional extraction as fallback
        traditional_issues = self._extract_issues(user_message, entities)
        
        # Combine both (semantic takes priority)
        issues = list(set(semantic_issues + traditional_issues)) if semantic_issues else traditional_issues
        
        if issues:
            diagnosis = self.repair_engine.diagnose_issue(issues, language)
            response = self._format_diagnosis(diagnosis, language)
            return {
                "response": response,
                "intent": "repair_diagnosis",
                "confidence": 0.9,
                "issues_detected": issues
            }
        else:
            # Ask for more details
            user_lower = user_message.lower()
            if any(word in user_lower for word in ["panne", "en panne", "tombe en panne", 
                                                    "ne démarre pas", "ne marche pas", "problème",
                                                    "problem", "broken", "not working", "won't start"]):
                response = msg["ask_details"]
            else:
                response = msg["ask_symptoms"]
            
            return {
                "response": response,
                "intent": "repair_diagnosis",
                "confidence": 0.6,
                "needs_clarification": True
            }
    
    def _extract_issues(self, text: str, entities: Dict[str, list]) -> list:
        """Extract car issues from text (French and English)"""
        text_lower = text.lower()
        issues = []
        
        # Use entities if available
        if entities.get("issues"):
            issues.extend(entities["issues"])
        
        # French to English mapping for common issues
        issue_mapping = {
            "battery": ["batterie", "ne démarre pas", "démarreur", "démarrage", "battery", "won't start"],
            "brake_pads": ["frein", "freins", "freinage", "grincement", "sifflement", "brake", "brakes", "squeaking"],
            "oil_change": ["huile", "vidange", "moteur", "huile moteur", "oil", "engine oil"],
            "transmission": ["transmission", "boîte de vitesses", "vitesse", "embrayage", "gearbox", "clutch"]
        }
        
        for issue_type, keywords in issue_mapping.items():
            if any(keyword in text_lower for keyword in keywords):
                if issue_type not in issues:
                    issues.append(issue_type)
        
        return issues
    
    def _format_diagnosis(self, diagnosis: Dict, language: str = "fr") -> str:
        """
        Format diagnosis results in the specified language
        
        Args:
            diagnosis: Diagnosis dictionary
            language: Language code ("fr" or "en")
        
        Returns:
            Formatted diagnosis string
        """
        # Multilingual labels
        labels = {
            "fr": {
                "diagnostic": "Diagnostic",
                "description": "Description",
                "estimated_cost": "Coût estimé",
                "diy_possible": "Réparation possible soi-même",
                "yes": "Oui",
                "no": "Non",
                "advice": "Conseil",
                "advice_text": "Si vous n'êtes pas sûr, consultez un mécanicien professionnel.",
                "description_unavailable": "Description non disponible"
            },
            "en": {
                "diagnostic": "Diagnosis",
                "description": "Description",
                "estimated_cost": "Estimated Cost",
                "diy_possible": "DIY Possible",
                "yes": "Yes",
                "no": "No",
                "advice": "Advice",
                "advice_text": "If you're not sure, consult a professional mechanic.",
                "description_unavailable": "Description not available"
            }
        }
        lbl = labels.get(language, labels["fr"])
        
        if not diagnosis.get("success"):
            return diagnosis.get("message", 
                lbl.get("description_unavailable", "Description not available"))
        
        issue_name = diagnosis.get("issue_name", diagnosis.get("issue", "problème" if language == "fr" else "problem"))
        description = diagnosis.get("description", lbl["description_unavailable"])
        cost = diagnosis.get("estimated_cost", lbl["estimated_cost"])
        diy = diagnosis.get("diy_possible", False)
        
        lines = [
            f"🔧 **{lbl['diagnostic']} : {issue_name}**",
            f"\n📝 **{lbl['description']} :** {description}",
            f"💰 **{lbl['estimated_cost']} :** {cost}",
            f"🔨 **{lbl['diy_possible']} :** {lbl['yes'] if diy else lbl['no']}",
            f"\n💡 **{lbl['advice']} :** {lbl['advice_text']}"
        ]
        
        return "\n".join(lines)

    # AJOUTER : Urgence du problème
    def get_urgency_level(self, issue_type):
        urgencies = {
            "brake_pads": "HAUTE - Consultez un mécanicien rapidement",
            "battery": "MOYENNE - Réparable dans les jours à venir",
            "oil_change": "BASSE - Planifiez dans les prochaines semaines"
    }