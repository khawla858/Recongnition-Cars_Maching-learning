"""
Handler for car specifications intent
"""
from typing import Dict, Optional, Any
from pathlib import Path
from src.chatbot.base_handler import BaseIntentHandler
from src.chatbot.car_specs_engine import CarSpecsEngine
from src.chatbot.nlp_patterns import NLPPatterns
from src.chatbot.semantic_understanding import SemanticUnderstanding


class CarSpecsHandler(BaseIntentHandler):
    """Handle car specifications requests"""
    
    def __init__(self, context: Optional[Dict[str, Any]] = None):
        super().__init__(context)
        self.specs_engine = CarSpecsEngine()
        self.nlp_patterns = NLPPatterns()
        self.semantic_understanding = SemanticUnderstanding()
    
    def can_handle(self, intent: str, entities: Dict[str, list], 
                   user_message: str) -> bool:
        """
        Check if intent is car_specs OR if we have context that suggests car_specs
        This allows context-based handling even when intent is "unknown"
        """
        # Direct match
        if intent == "car_specs":
            return True
        
        # Context-based inference: if intent is unknown but we have brand/model context
        if intent == "unknown" and self.context:
            # If we have a brand or model in context, likely a car_specs follow-up
            if self.context.get("last_brand") or self.context.get("last_model"):
                # Also check if user message mentions a model
                if entities.get("models") or entities.get("brands"):
                    return True
                # Or if last intent was car_specs
                if self.context.get("last_intent") == "car_specs":
                    return True
        
        return False
    
    def get_required_entities(self) -> list:
        """Car specs requires at least a brand"""
        return ["brands"]
    
    def handle(self, intent: str, entities: Dict[str, list], 
               user_message: str, image_path: Optional[Path] = None) -> Dict[str, Any]:
        """Generate car specs response using context if needed"""
        # Detect language from user message
        language = self.nlp_patterns.detect_language(user_message)
        
        # Multilingual messages
        messages = {
            "fr": {
                "ask_brand": "Quelle marque vous intéresse ? (ex: Toyota, BMW, Mercedes)",
                "ask_brand_model": "Je peux vous donner les spécifications d'une voiture. Quelle marque et quel modèle vous intéresse ? (ex: Toyota Corolla)",
                "not_found": "Désolé, je n'ai pas trouvé les spécifications pour {brand} {model}. Pouvez-vous vérifier le nom de la marque et du modèle ?",
                "specs_title": "Spécifications de {brand} {model}:\n\n"
            },
            "en": {
                "ask_brand": "Which brand are you interested in? (e.g., Toyota, BMW, Mercedes)",
                "ask_brand_model": "I can give you car specifications. Which brand and model are you interested in? (e.g., Toyota Corolla)",
                "not_found": "Sorry, I couldn't find specifications for {brand} {model}. Could you check the brand and model name?",
                "specs_title": "Specifications for {brand} {model}:\n\n"
            }
        }
        msg = messages[language]
        
        # AGGRESSIVE CONTEXT USAGE: Use context even if entities are missing
        # Priority: 1) Current message entities, 2) Context entities (ONLY if brand matches), 3) Ask for clarification
        
        # SEMANTIC UNDERSTANDING: Detect if user wants a list of models
        # Uses semantic similarity - understands any formulation naturally
        is_listing_request, listing_confidence = self.semantic_understanding.understands_listing_request(user_message)
        
        # Get brand: from current message OR from context
        brand = None
        brand_from_message = entities.get("brands")
        brand_from_context = self.context.get("last_brand")
        
        if brand_from_message:
            brand = brand_from_message[0]
        elif brand_from_context:
            brand = brand_from_context
        
        # If user is asking for a list of models, return just the list
        if is_listing_request and brand:
            available_models = self.specs_engine.list_models_for_brand(brand)
            if available_models:
                if language == "fr":
                    if len(available_models) <= 10:
                        response = f"📋 Modèles {brand} disponibles ({len(available_models)} modèles) :\n\n"
                        response += ", ".join(available_models)
                    else:
                        response = f"📋 Modèles {brand} disponibles ({len(available_models)} modèles) :\n\n"
                        response += ", ".join(available_models[:10])
                        response += f"\n\n... et {len(available_models) - 10} autres modèles."
                else:
                    if len(available_models) <= 10:
                        response = f"📋 Available {brand} models ({len(available_models)} models):\n\n"
                        response += ", ".join(available_models)
                    else:
                        response = f"📋 Available {brand} models ({len(available_models)} models):\n\n"
                        response += ", ".join(available_models[:10])
                        response += f"\n\n... and {len(available_models) - 10} more models."
                
                return {
                    "response": response,
                    "intent": "car_specs",
                    "confidence": 0.9,
                    "entities_used": {"brand": brand, "model": None}
                }
            else:
                if language == "fr":
                    response = f"Aucun modèle trouvé pour {brand}."
                else:
                    response = f"No models found for {brand}."
                return {
                    "response": response,
                    "intent": "car_specs",
                    "confidence": 0.5,
                    "entities_used": {"brand": brand, "model": None}
                }
        
        # SEMANTIC UNDERSTANDING: Detect if user is asking for another model
        # Uses semantic similarity, not rigid keywords - understands any formulation
        asking_for_another_model, another_model_confidence = self.semantic_understanding.understands_request_for_another_model(
            user_message, self.context
        )
        
        # Get model: from current message OR from context (ONLY if brand matches)
        model = ""
        model_from_message = entities.get("models")
        model_from_context = self.context.get("last_model")
        
        # If user is asking for another model, we need special handling
        if asking_for_another_model and brand:
            available_models = self.specs_engine.list_models_for_brand(brand)
            
            if len(available_models) <= 1:
                # Only one model (or none) - can't give another
                if language == "fr":
                    if len(available_models) == 1:
                        response = f"Je suis désolé, mais {brand} n'a qu'un seul modèle disponible : {available_models[0]}. Il n'y a pas d'autres modèles pour cette marque."
                    else:
                        response = f"Je suis désolé, mais je n'ai trouvé aucun modèle pour {brand}."
                else:
                    if len(available_models) == 1:
                        response = f"I'm sorry, but {brand} only has one model available: {available_models[0]}. There are no other models for this brand."
                    else:
                        response = f"I'm sorry, but I couldn't find any models for {brand}."
                
                return {
                    "response": response,
                    "intent": "car_specs",
                    "confidence": 0.9,
                    "entities_used": {"brand": brand, "model": None}
                }
            
            # Multiple models available - find a different one
            if model_from_context and model_from_context in available_models:
                # Get a different model (not the one from context)
                other_models = [m for m in available_models if m != model_from_context]
                if other_models:
                    model = other_models[0]  # Use first different model
                else:
                    model = available_models[0]  # Fallback (shouldn't happen)
            else:
                # No context model, or context model not in list - use second model
                if len(available_models) > 1:
                    model = available_models[1]  # Use second model
                else:
                    model = available_models[0]  # Fallback
        
        elif model_from_message:
            model = model_from_message[0]
        elif model_from_context:
            # IMPORTANT: Only use context model if brand matches OR no brand was mentioned
            # This prevents using "Camry" when user asks about "Mazda"
            if not brand_from_message:  # User didn't mention a new brand in current message
                # Use context model only if brand from context matches current brand
                if brand == brand_from_context or not brand:
                    model = model_from_context
            # If user mentioned a new brand in current message, don't use old model from context
            # (brand_from_message is present, so we skip using model_from_context)
        
        # If we still don't have a brand, ask for it
        if not brand:
            # Check if we're waiting for clarification
            if self.context.get("conversation_state") == "waiting_clarification":
                pending = self.context.get("pending_entities", {})
                if "brands" in pending:
                    return {
                        "response": msg["ask_brand"],
                        "intent": "car_specs",
                        "confidence": 0.5,
                        "needs_clarification": True,
                        "required_entities": {"brands": "marque" if language == "fr" else "brand"},
                        "entities_used": {}  # No entities used yet
                    }
            
            return {
                "response": msg["ask_brand_model"],
                "intent": "car_specs",
                "confidence": 0.5,
                "needs_clarification": True,
                "required_entities": {"brands": "marque" if language == "fr" else "brand", 
                                     "models": "modèle" if language == "fr" else "model"},
                "entities_used": {}  # No entities used yet
            }
        
        # Get specs (model can be empty - will return first model or None)
        specs = self.specs_engine.get_specs(brand, model)
        
        if specs:
            # If no model was specified, get the actual model name from specs
            if not model:
                # Find which model this is
                available_models = self.specs_engine.list_models_for_brand(brand)
                if available_models:
                    # Use the first model (or could show all)
                    model = available_models[0]
                    # Update specs to be for this specific model
                    specs = self.specs_engine.get_specs(brand, model)
            
            # Format specs in the detected language
            formatted_specs = self.specs_engine.format_specs(specs, language)
            
            # If no model was specified, mention that we're showing one model
            if not entities.get("models"):
                if language == "fr":
                    title = f"Spécifications de {brand} {model} (exemple parmi les modèles disponibles) :\n\n"
                else:
                    title = f"Specifications for {brand} {model} (example from available models) :\n\n"
            else:
                title = msg["specs_title"].format(brand=brand, model=model)
            
            response = title + formatted_specs
            
            # If multiple models available, mention them
            available_models = self.specs_engine.list_models_for_brand(brand)
            if len(available_models) > 1 and not entities.get("models"):
                if language == "fr":
                    response += f"\n\n💡 Autres modèles {brand} disponibles : {', '.join(available_models[:5])}"
                    if len(available_models) > 5:
                        response += f" et {len(available_models) - 5} autres..."
                else:
                    response += f"\n\n💡 Other available {brand} models: {', '.join(available_models[:5])}"
                    if len(available_models) > 5:
                        response += f" and {len(available_models) - 5} more..."
            
            return {
                "response": response,
                "intent": "car_specs",
                "confidence": 0.9,
                "entities_used": {"brand": brand, "model": model if model else None}
            }
        else:
            # Brand not found or no models available
            if brand in self.specs_engine.specs_db:
                # Brand exists but model not found
                available_models = self.specs_engine.list_models_for_brand(brand)
                if available_models:
                    if language == "fr":
                        response = f"Je n'ai pas trouvé le modèle '{model}' pour {brand}. Modèles disponibles : {', '.join(available_models[:5])}"
                    else:
                        response = f"I couldn't find model '{model}' for {brand}. Available models: {', '.join(available_models[:5])}"
                else:
                    response = msg["not_found"].format(brand=brand, model=model)
            else:
                # Brand not found
                response = msg["not_found"].format(brand=brand, model=model)
            
            return {
                "response": response,
                "intent": "car_specs",
                "confidence": 0.5,
                "needs_clarification": True,
                "entities_used": {"brand": brand if brand else None, "model": model if model else None}
            }
    
    # AJOUTER : Gestion des années
    def get_year_from_message(text):
        """Extrait l'année du message utilisateur"""
        import re
    # Patterns pour années : 2020, '2020', '2020-2022', '2018 à 2020'
        patterns = [
           r'\b(19|20)\d{2}\b',  # 2020, 2018
           r'\b\d{4}\s*[-à]\s*\d{4}\b',  # 2020-2022
    ]

