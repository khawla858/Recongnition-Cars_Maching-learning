"""
Repair and maintenance recommendation engine for the chatbot
"""
import json
from pathlib import Path
from typing import Dict, List, Optional
from src.config import CAR_REPAIRS_DB
from src.logger import setup_logger

logger = setup_logger(__name__)

class RepairEngine:
    """Provide repair and maintenance recommendations"""
    
    def __init__(self, repairs_db_path: Path = CAR_REPAIRS_DB):
        self.repairs_db = self._load_repairs_db(repairs_db_path)
    
    def _load_repairs_db(self, path: Path) -> Dict:
        """Load repairs and maintenance database"""
        try:
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading repairs database: {e}")
        
        return {"common_issues": {}}
    
    # Multilingual issue descriptions
    ISSUE_DESCRIPTIONS = {
        "fr": {
            "battery": "Votre batterie est probablement déchargée ou défectueuse. Cela peut être causé par des phares laissés allumés, un alternateur défectueux, ou une batterie vieillissante.",
            "brake_pads": "Vos plaquettes de frein sont probablement usées. C'est normal après plusieurs milliers de kilomètres. Il est important de les remplacer pour votre sécurité.",
            "oil_change": "Il est temps de faire une vidange d'huile. L'huile moteur doit être changée régulièrement pour maintenir le moteur en bon état.",
            "transmission": "Il y a un problème avec votre transmission. Cela peut être grave et nécessite l'attention d'un professionnel."
        },
        "en": {
            "battery": "Your battery is probably dead or defective. This can be caused by lights left on, a faulty alternator, or an aging battery.",
            "brake_pads": "Your brake pads are probably worn. This is normal after several thousand miles. It's important to replace them for your safety.",
            "oil_change": "It's time for an oil change. Engine oil must be changed regularly to keep the engine in good condition.",
            "transmission": "There is a problem with your transmission. This can be serious and requires professional attention."
        }
    }
    
    ISSUE_NAMES = {
        "fr": {
            "battery": "Problème de batterie",
            "brake_pads": "Plaquettes de frein",
            "oil_change": "Vidange d'huile",
            "transmission": "Problème de transmission"
        },
        "en": {
            "battery": "Battery problem",
            "brake_pads": "Brake pads",
            "oil_change": "Oil change",
            "transmission": "Transmission problem"
        }
    }
    
    def diagnose_issue(self, symptoms: List[str], language: str = "fr") -> Dict:
        """
        Diagnose car issue based on symptoms
        
        Args:
            symptoms: List of symptoms
            language: Language code ("fr" or "en")
        
        Returns:
            Diagnosis and repair recommendations
        """
        symptoms_lower = [s.lower() for s in symptoms]
        matches = {}
        
        for issue_type, issue_data in self.repairs_db.get("common_issues", {}).items():
            issue_symptoms = [s.lower() for s in issue_data.get("symptoms", [])]
            matching_symptoms = sum(1 for s in symptoms_lower if s in issue_symptoms)
            
            if matching_symptoms > 0:
                matches[issue_type] = {
                    "match_count": matching_symptoms,
                    "data": issue_data
                }
        
        # Multilingual messages
        messages = {
            "fr": {
                "not_found": "Je n'ai pas pu identifier le problème à partir des symptômes décrits. Pouvez-vous donner plus de détails sur ce qui ne fonctionne pas ?",
                "message_template": "D'après vos symptômes, il s'agit probablement d'un problème de {issue_name}.",
                "cost_unavailable": "Non disponible"
            },
            "en": {
                "not_found": "I couldn't identify the problem from the symptoms described. Can you give more details about what's not working?",
                "message_template": "Based on your symptoms, this is probably a {issue_name} problem.",
                "cost_unavailable": "Not available"
            }
        }
        msg = messages.get(language, messages["fr"])
        
        if not matches:
            return {
                "success": False,
                "message": msg["not_found"]
            }
        
        best_match = max(matches.items(), key=lambda x: x[1]["match_count"])
        issue_type, match_data = best_match
        
        # Get description in the specified language
        descriptions = self.ISSUE_DESCRIPTIONS.get(language, self.ISSUE_DESCRIPTIONS["fr"])
        description = descriptions.get(issue_type, match_data["data"].get("description", ""))
        
        # Get issue name in the specified language
        issue_names = self.ISSUE_NAMES.get(language, self.ISSUE_NAMES["fr"])
        issue_name = issue_names.get(issue_type, issue_type)
        
        # Format cost
        cost = match_data["data"].get("estimated_cost", msg["cost_unavailable"])
        if isinstance(cost, (int, float)):
            cost_str = f"{cost}€" if language == "fr" else f"${cost}"
        else:
            cost_str = cost
        
        return {
            "success": True,
            "issue": issue_type,
            "issue_name": issue_name,
            "description": description,
            "estimated_cost": cost_str,
            "diy_possible": match_data["data"].get("diy_possible", False),
            "message": msg["message_template"].format(issue_name=issue_name)
        }
    
    # AJOUTER : Arbre de décision interactif
    def interactive_diagnosis(self, symptoms, language):
       """Diagnostic interactif avec questions/réponses"""
       questions = {
         "battery": [
             {"q": "Les phares s'allument-ils ?", "yes": "alternator", "no": "battery"},
             {"q": "Entendez-vous un clic au démarrage ?", "yes": "starter", "no": "battery"}
        ]
    }
