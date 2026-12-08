"""
Intent detection for the chatbot - Hybrid semantic + pattern-based detection
"""
import json
import re
from typing import Dict, Tuple, List
from pathlib import Path
from src.config import CHATBOT_KNOWLEDGE_BASE
from src.chatbot.nlp_patterns import NLPPatterns
from src.chatbot.nlp_engine import NLPEngine
from src.logger import setup_logger

logger = setup_logger(__name__)

# Try to import semantic detector
try:
    from src.chatbot.semantic_intent_detector import SemanticIntentDetector
    SEMANTIC_AVAILABLE = True
except ImportError:
    SEMANTIC_AVAILABLE = False
    logger.warning("Semantic intent detector not available, using pattern-based only")

class IntentDetector:
    """
    Hybrid intent detection: Semantic understanding + Pattern matching
    Understands user intent naturally like a human, not just pattern matching
    """
    
    def __init__(self, knowledge_base_path: Path = CHATBOT_KNOWLEDGE_BASE):
        self.knowledge_base = self._load_knowledge_base(knowledge_base_path)
        self.nlp_patterns = NLPPatterns()
        self.nlp_engine = NLPEngine()
        
        # Initialize semantic detector if available
        self.semantic_detector = None
        if SEMANTIC_AVAILABLE:
            try:
                self.semantic_detector = SemanticIntentDetector()
                logger.info("Hybrid intent detection enabled (semantic + patterns)")
            except Exception as e:
                logger.warning(f"Could not initialize semantic detector: {e}")
                self.semantic_detector = None
    
    def _load_knowledge_base(self, path: Path) -> Dict:
        """Load knowledge base with intents and patterns"""
        try:
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading knowledge base: {e}")
        
        return {"intents": {}}
    
    def detect_intent(self, user_input: str) -> Tuple[str, float]:
        """
        Detect user intent using hybrid approach: Semantic understanding + Pattern matching
        More natural understanding - works even with different wordings
        
        Args:
            user_input: User message text
        
        Returns:
            Tuple of (intent_name, confidence)
        """
        if not user_input or not user_input.strip():
            return "unknown", 0.0
        
        user_input = user_input.strip()
        user_input_lower = user_input.lower()
        
        # STEP 1: Try semantic detection first (more natural understanding)
        semantic_intent = None
        semantic_confidence = 0.0
        if self.semantic_detector:
            try:
                semantic_intent, semantic_confidence = self.semantic_detector.detect_intent_semantic(user_input)
                if semantic_confidence > 0.5:  # High confidence from semantic
                    logger.info(f"Semantic detection: {semantic_intent} (confidence: {semantic_confidence:.2f})")
                    return semantic_intent, semantic_confidence
            except Exception as e:
                logger.warning(f"Semantic detection failed: {e}, falling back to patterns")
        
        # STEP 2: Pattern-based detection (for exact matches or fallback)
        language = self.nlp_patterns.detect_language(user_input)
        intent_scores: Dict[str, float] = {}
        
        # Check all intents using enhanced patterns
        all_intents = [
            "greet", "help", "car_specs", "repair_diagnosis", 
            "recommendation", "image_analysis"
        ]
        
        for intent in all_intents:
            confidence, matched = self.nlp_patterns.match_patterns(
                user_input, intent, language
            )
            # Also try with the other language if confidence is low
            if confidence < 0.5:
                other_language = "en" if language == "fr" else "fr"
                other_confidence, other_matched = self.nlp_patterns.match_patterns(
                    user_input, intent, other_language
                )
                if other_confidence > confidence:
                    confidence = other_confidence
                    matched = other_matched
            
            if confidence > 0:
                intent_scores[intent] = confidence
                logger.debug(f"Pattern intent '{intent}' matched with confidence {confidence:.2f}")
        
        # STEP 3: Combine semantic and pattern results
        if semantic_intent and semantic_confidence > 0.3:
            # Boost semantic result if pattern also matches
            if semantic_intent in intent_scores:
                combined_confidence = max(semantic_confidence, intent_scores[semantic_intent]) * 1.1
                combined_confidence = min(combined_confidence, 1.0)
                logger.info(f"Combined detection: {semantic_intent} (semantic: {semantic_confidence:.2f}, pattern: {intent_scores[semantic_intent]:.2f}, combined: {combined_confidence:.2f})")
                return semantic_intent, combined_confidence
            # Use semantic if it has decent confidence
            elif semantic_confidence > 0.4:
                return semantic_intent, semantic_confidence
        
        # STEP 4: Use pattern results if available
        if intent_scores:
            best_intent = max(intent_scores, key=intent_scores.get)
            best_confidence = intent_scores[best_intent]
            
            if best_confidence >= 0.3:
                logger.info(f"Pattern detection: {best_intent} (confidence: {best_confidence:.2f})")
                return best_intent, best_confidence
        
        # STEP 5: Check knowledge base patterns (final fallback)
        for intent_name, intent_data in self.knowledge_base.get("intents", {}).items():
            if intent_name not in intent_scores:
                for pattern in intent_data.get("patterns", []):
                    pattern_lower = pattern.lower()
                    if pattern_lower in user_input_lower:
                        confidence = 0.8 if pattern_lower == user_input_lower else 0.6
                        if intent_name not in intent_scores or confidence > intent_scores[intent_name]:
                            intent_scores[intent_name] = confidence
        
        if intent_scores:
            best_intent = max(intent_scores, key=intent_scores.get)
            best_confidence = intent_scores[best_intent]
            if best_confidence >= 0.3:
                return best_intent, best_confidence
        
        # STEP 6: Use semantic result even with low confidence if available
        if semantic_intent and semantic_confidence > 0.3:
            logger.info(f"Using semantic detection (low confidence): {semantic_intent} ({semantic_confidence:.2f})")
            return semantic_intent, semantic_confidence
        
        # No intent detected
        logger.warning(f"No intent detected for: '{user_input}'")
        return "unknown", 0.3
    
    def detect_multiple_intents(self, user_input: str) -> List[Tuple[str, float]]:
        """
        Detect multiple possible intents (for complex queries)
        
        Args:
            user_input: User message text
        
        Returns:
            List of (intent_name, confidence) tuples, sorted by confidence
        """
        if not user_input or not user_input.strip():
            return [("unknown", 0.0)]
        
        user_input = user_input.strip()
        language = self.nlp_patterns.detect_language(user_input)
        
        intent_scores: Dict[str, float] = {}
        
        # Check all intents
        all_intents = [
            "greet", "help", "car_specs", "repair_diagnosis", 
            "recommendation", "image_analysis"
        ]
        
        for intent in all_intents:
            confidence, _ = self.nlp_patterns.match_patterns(user_input, intent, language)
            if confidence > 0.3:  # Lower threshold for multiple intents
                intent_scores[intent] = confidence
        
        # Sort by confidence (highest first)
        sorted_intents = sorted(intent_scores.items(), key=lambda x: x[1], reverse=True)
        
        return sorted_intents if sorted_intents else [("unknown", 0.3)]
    
    def get_response_template(self, intent: str) -> str:
        """Get response template for detected intent (French and English)"""
        # French responses
        french_responses = {
            "greet": "Bonjour ! Je suis là pour vous aider avec la reconnaissance de voitures et les informations automobiles. Vous pouvez uploader une image, poser des questions sur les spécifications, ou obtenir des conseils de maintenance !",
            "help": "Je peux vous aider avec :\n• Détection et identification de voitures à partir d'images\n• Spécifications techniques des voitures\n• Diagnostics de réparation et maintenance\n• Recommandations de voitures",
            "repair_diagnosis": "Je peux vous aider à diagnostiquer le problème. Pouvez-vous me donner plus de détails sur les symptômes ? Par exemple : la voiture ne démarre pas, les freins grincent, etc.",
            "car_specs": "Je peux vous donner les spécifications d'une voiture. Quelle marque et quel modèle vous intéresse ?",
            "recommendation": "Je peux vous recommander des voitures selon vos besoins. Que recherchez-vous ? (économique, familiale, sportive, etc.)",
            "unknown": "Je ne suis pas sûr de comprendre. Pouvez-vous reformuler votre question ? Je peux vous aider avec les pannes, les spécifications de voitures, ou les recommandations."
        }
        
        if intent in french_responses:
            return french_responses[intent]
        
        # Fallback to knowledge base (English)
        intent_data = self.knowledge_base.get("intents", {}).get(intent, {})
        responses = intent_data.get("responses", ["Je ne suis pas sûr de comprendre. Pouvez-vous reformuler ?"])
        return responses[0] if responses else "Je ne suis pas sûr de comprendre. Pouvez-vous reformuler ?"
    
    # AJOUTER : Apprentissage des nouveaux patterns
    def learn_new_pattern(self, intent, example):
       """Apprend un nouveau pattern à partir d'un exemple"""
       self.knowledge_base["intents"][intent]["patterns"].append(example)