"""
Car specifications database engine for the chatbot
"""
import json
from pathlib import Path
from typing import Dict, Optional, List
from src.config import CAR_SPECS_DB
from src.logger import setup_logger
from src.chatbot.nlp_patterns import NLPPatterns

logger = setup_logger(__name__)

class CarSpecsEngine:
    """Retrieve and provide car specifications"""
    
    # Translation dictionary for spec keys
    SPEC_TRANSLATIONS = {
        "fr": {
            "fuel_consumption": "Consommation",
            "power": "Puissance",
            "engine": "Moteur",
            "max_speed": "Vitesse maximale",
            "acceleration": "Accélération",
            "seats": "Places",
            "price": "Prix",
            "year": "Année",
            "transmission": "Transmission",
            "fuel_type": "Type de carburant",
            "horsepower": "Puissance",
            "torque": "Couple",
            "mpg": "Consommation (MPG)",
            "mpg_city": "Consommation ville (MPG)",
            "mpg_highway": "Consommation autoroute (MPG)",
            "drivetrain": "Transmission",
            "category": "Catégorie",
            "fuel": "Carburant",
            "use_cases": "Cas d'usage",
            "features": "Caractéristiques",
            "safety_rating": "Note de sécurité",
            "cargo_space": "Espace de chargement",
            "price_range": "Gamme de prix"
        },
        "en": {
            "fuel_consumption": "Fuel Consumption",
            "power": "Power",
            "engine": "Engine",
            "max_speed": "Max Speed",
            "acceleration": "Acceleration",
            "seats": "Seats",
            "price": "Price",
            "year": "Year",
            "transmission": "Transmission",
            "fuel_type": "Fuel Type",
            "horsepower": "Horsepower",
            "torque": "Torque",
            "mpg": "MPG",
            "mpg_city": "MPG City",
            "mpg_highway": "MPG Highway",
            "drivetrain": "Drivetrain",
            "category": "Category",
            "fuel": "Fuel",
            "use_cases": "Use Cases",
            "features": "Features",
            "safety_rating": "Safety Rating",
            "cargo_space": "Cargo Space",
            "price_range": "Price Range"
        }
    }
    
    # Translation dictionary for spec values (textual values that need translation)
    VALUE_TRANSLATIONS = {
        "fr": {
            # Fuel types
            "regular unleaded": "Essence ordinaire",
            "premium unleaded": "Essence premium",
            "premium unleaded (recommended)": "Essence premium (recommandé)",
            "diesel": "Diesel",
            "electric": "Électrique",
            "hybrid": "Hybride",
            
            # Drivetrain
            "REAR WHEEL DRIVE": "Propulsion arrière",
            "FRONT WHEEL DRIVE": "Traction avant",
            "ALL WHEEL DRIVE": "Transmission intégrale",
            "FOUR WHEEL DRIVE": "Quatre roues motrices",
            
            # Categories
            "suv": "SUV",
            "coupe": "Coupé",
            "sedan": "Berline",
            "hatchback": "Hayon",
            "convertible": "Cabriolet",
            "truck": "Camion",
            "van": "Fourgonnette",
            
            # Use cases
            "family": "Familiale",
            "outdoor": "Plein air",
            "sport": "Sport",
            "luxury": "Luxe",
            "economy": "Économique",
            "performance": "Performance"
        },
        "en": {
            # Keep English values as-is (no translation needed)
        }
    }
    
    def __init__(self, specs_db_path: Path = CAR_SPECS_DB):
        self.specs_db = self._load_specs_db(specs_db_path)
        self.nlp_patterns = NLPPatterns()
    
    def _load_specs_db(self, path: Path) -> Dict:
        """Load car specifications database"""
        try:
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading specs database: {e}")
        
        return {}
    
    def get_specs(self, brand: str, model: str = "") -> Optional[Dict]:
        """
        Get specifications for a car

        Args:
            brand: Car brand
            model: Car model (optional, if empty, returns first model or list)

        Returns:
            Specifications dictionary or None
        """
        brand = brand.strip().title()
        model = model.strip().title() if model else ""

        # If brand exists in database
        if brand in self.specs_db:
            # If model is specified, return that model's specs
            if model and model in self.specs_db[brand]:
                return self.specs_db[brand][model]
            
            # If no model specified, return the first available model's specs
            # (or could return a summary of all models)
            if not model and self.specs_db[brand]:
                # Get first model as default
                first_model = list(self.specs_db[brand].keys())[0]
                return self.specs_db[brand][first_model]
        
        return None
    
    def list_models_for_brand(self, brand: str) -> List[str]:
        """
        List all available models for a brand
        
        Args:
            brand: Car brand
            
        Returns:
            List of model names
        """
        brand = brand.strip().title()
        if brand in self.specs_db:
            return list(self.specs_db[brand].keys())
        return []
    
    def _translate_value(self, value: any, language: str) -> str:
        """
        Translate a value if it's a string that needs translation
        
        Args:
            value: Value to translate (can be string, number, list, etc.)
            language: Target language ("fr" or "en")
        
        Returns:
            Translated value or original value
        """
        # Only translate strings
        if not isinstance(value, str):
            return value
        
        # Get value translations for the language
        value_translations = self.VALUE_TRANSLATIONS.get(language, {})
        
        # Check if value needs translation
        value_lower = value.strip()
        if value_lower in value_translations:
            return value_translations[value_lower]
        
        # Check case-insensitive match
        for eng_value, translated_value in value_translations.items():
            if value_lower.lower() == eng_value.lower():
                return translated_value
        
        # Return original value if no translation found
        return value
    
    def format_specs(self, specs: Dict, language: str = "fr") -> str:
        """
        Format specifications for display in the specified language
        
        Args:
            specs: Specifications dictionary
            language: Language code ("fr" or "en")
        
        Returns:
            Formatted specifications string
        """
        if not specs:
            if language == "en":
                return "Specifications not available"
            return "Spécifications non disponibles"
        
        lines = []
        key_translations = self.SPEC_TRANSLATIONS.get(language, self.SPEC_TRANSLATIONS["fr"])
        
        for key, value in specs.items():
            # Skip null/None values
            if value is None:
                continue
            
            # Translate the key
            if key.lower() in key_translations:
                translated_key = key_translations[key.lower()]
            else:
                # Fallback: format the key
                translated_key = key.replace("_", " ").title()
            
            # Translate the value if it's a string
            if isinstance(value, str):
                translated_value = self._translate_value(value, language)
            elif isinstance(value, list):
                # Translate list items
                translated_value = ", ".join([
                    self._translate_value(str(item), language) if isinstance(item, str) else str(item)
                    for item in value
                ])
            else:
                # Keep numeric values as-is
                translated_value = value
            
            lines.append(f"• {translated_key}: {translated_value}")
        
        return "\n".join(lines)
    
    # AJOUTER : Comparaison entre modèles
    def compare_specs(self, brand1, model1, brand2, model2):
         """Compare deux modèles côte à côte"""
         pass

