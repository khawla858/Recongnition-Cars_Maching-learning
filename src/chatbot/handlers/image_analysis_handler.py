"""
Handler for image analysis intent
"""
from typing import Dict, Optional, Any
from pathlib import Path
from src.chatbot.base_handler import BaseIntentHandler
from src.chatbot.vision_engine import VisionEngine
from src.chatbot.nlp_patterns import NLPPatterns


class ImageAnalysisHandler(BaseIntentHandler):
    """Handle image analysis requests"""
    
    def __init__(self, context: Optional[Dict[str, Any]] = None):
        super().__init__(context)
        self.vision_engine = VisionEngine()
        self.nlp_patterns = NLPPatterns()
    
    def can_handle(self, intent: str, entities: Dict[str, list], 
                   user_message: str) -> bool:
        """Check if intent is image_analysis"""
        return intent == "image_analysis"
    
    def handle(self, intent: str, entities: Dict[str, list], 
               user_message: str, image_path: Optional[Path] = None) -> Dict[str, Any]:
        """Generate image analysis response"""
        # Detect language from user message
        language = self.nlp_patterns.detect_language(user_message)
        
        # Multilingual messages
        messages = {
            "fr": {
                "no_image": "Je peux analyser des images de voitures. Veuillez uploader une image pour que je puisse l'analyser.",
                "error": "Erreur lors de l'analyse de l'image.",
                "detected": "Voitures détectées :",
                "unknown": "Inconnu",
                "confidence": "confiance"
            },
            "en": {
                "no_image": "I can analyze car images. Please upload an image for me to analyze.",
                "error": "Error analyzing image.",
                "detected": "Cars detected:",
                "unknown": "Unknown",
                "confidence": "confidence"
            }
        }
        msg = messages[language]
        
        if not image_path:
            return {
                "response": msg["no_image"],
                "intent": "image_analysis",
                "confidence": 0.5,
                "needs_image": True
            }
        
        # Analyze image with language parameter
        analysis = self.vision_engine.analyze_image(image_path, language)
        
        if analysis.get("success"):
            response = self._format_analysis(analysis, language)
            return {
                "response": response,
                "intent": "image_analysis",
                "confidence": 0.9,
                "num_cars": analysis.get("num_cars", 0),
                "cars": analysis.get("cars", [])
            }
        else:
            return {
                "response": analysis.get("message", msg["error"]),
                "intent": "image_analysis",
                "confidence": 0.5
            }
    
    def _format_analysis(self, analysis: Dict, language: str = "fr") -> str:
        """
        Format image analysis results in the specified language
        
        Args:
            analysis: Analysis dictionary
            language: Language code ("fr" or "en")
        
        Returns:
            Formatted analysis string
        """
        # Multilingual messages
        messages = {
            "fr": {
                "no_cars": "Aucune voiture détectée dans l'image.",
                "detected": "Voitures détectées :",
                "unknown": "Inconnu",
                "confidence": "confiance"
            },
            "en": {
                "no_cars": "No cars detected in the image.",
                "detected": "Cars detected:",
                "unknown": "Unknown",
                "confidence": "confidence"
            }
        }
        msg = messages.get(language, messages["fr"])
        
        if analysis.get("num_cars", 0) == 0:
            return analysis.get("message", msg["no_cars"])
        
        lines = [analysis.get("message", msg["detected"])]
        for car in analysis.get("cars", []):
            brand = car.get("brand", msg["unknown"])
            model = car.get("model", "")
            confidence = car.get("confidence", 0)
            lines.append(f"\n🚗 {brand} {model} ({msg['confidence']}: {confidence:.0%})")
        
        return "\n".join(lines)
 
    
    # AJOUTER : Suggestions après analyse
    def _add_suggestions(self, analysis):
        """Ajoute des suggestions basées sur l'analyse"""
        if analysis.get("num_cars") > 0:
               return "\n\n💡 Vous pouvez demander :\n• Spécifications de cette voiture\n• Problèmes fréquents\n• Recommandations similaires"