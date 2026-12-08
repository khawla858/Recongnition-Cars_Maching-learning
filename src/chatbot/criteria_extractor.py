"""
Extract user criteria from natural language text
"""
import re
from typing import Dict, List, Optional
from src.logger import setup_logger

logger = setup_logger(__name__)

class CriteriaExtractor:
    """Extract recommendation criteria from user text"""
    
    def __init__(self):
        # Patterns for extracting criteria (French and English)
        # ✅ AMÉLIORÉ: Patterns plus flexibles pour capturer différents formats
        self.price_patterns = [
            (r'budget\s*(?:de|à|max|maximum)?\s*(\d+(?:\s*\d+)*)\s*(?:€|\$|euros?|dollars?)', 'max_price'),
            (r'prix\s*(?:de|à|max|maximum|avec)?\s*(\d+(?:\s*\d+)*)\s*(?:€|\$|euros?|dollars?)', 'max_price'),
            (r'(\d+(?:\s*\d+)*)\s*(?:€|\$|euros?|dollars?)\s*(?:max|maximum)?', 'max_price'),
            (r'moins\s*de\s*(\d+(?:\s*\d+)*)\s*(?:€|\$|euros?|dollars?)', 'max_price'),
            (r'under\s*\$?\s*(\d+(?:,\d+)*)', 'max_price'),
            (r'budget\s*(?:of|up\s*to)?\s*\$?\s*(\d+(?:,\d+)*)', 'max_price'),
            (r'(\d+(?:,\d+)*)\s*(?:€|\$|euros?|dollars?)', 'max_price'),  # Pattern simple pour "200000 $"
            (r'avec\s*prix\s*(?:de|à)?\s*(\d+(?:\s*\d+)*)\s*(?:€|\$|euros?|dollars?)', 'max_price'),  # "avec prix de 200000 $"
        ]
        
        self.mpg_patterns = [
            (r'consommation\s*(?:de|à|min|minimum)?\s*(\d+)\s*(?:mpg|l/100km|litres?)', 'min_mpg'),
            (r'(\d+)\s*(?:mpg|l/100km)\s*(?:min|minimum)?', 'min_mpg'),
            (r'au\s*moins\s*(\d+)\s*(?:mpg|l/100km)', 'min_mpg'),
            (r'at\s*least\s*(\d+)\s*mpg', 'min_mpg'),
            (r'minimum\s*(\d+)\s*mpg', 'min_mpg'),
        ]
        
        self.horsepower_patterns = [
            (r'puissance\s*(?:de|à|min|minimum)?\s*(\d+)\s*(?:cv|hp|ch)', 'min_horsepower'),
            (r'(\d+)\s*(?:cv|hp|ch)\s*(?:min|minimum)?', 'min_horsepower'),
            (r'au\s*moins\s*(\d+)\s*(?:cv|hp|ch)', 'min_horsepower'),
            (r'at\s*least\s*(\d+)\s*(?:hp|horsepower)', 'min_horsepower'),
        ]
        
        self.seats_patterns = [
            (r'(\d+)\s*places?', 'min_seats'),
            (r'(\d+)\s*seats?', 'min_seats'),
            (r'pour\s*(\d+)\s*personnes?', 'min_seats'),
            (r'for\s*(\d+)\s*people', 'min_seats'),
        ]
        
        self.category_keywords = {
            "hatchback": ["hatchback", "citadine", "compacte"],
            "sedan": ["sedan", "berline"],
            "suv": ["suv", "4x4", "tout-terrain"],
            "coupe": ["coupe", "coupé"],
            "wagon": ["wagon", "break", "combi"],
            "convertible": ["convertible", "cabriolet", "décapotable"],
            "minivan": ["minivan", "monospace", "van"],
            "pickup": ["pickup", "pick-up", "camionnette"]
        }
        
        self.fuel_type_keywords = {
            "hybrid": ["hybride", "hybrid"],
            "electric": ["électrique", "electric", "ev", "véhicule électrique"],
            "diesel": ["diesel"],
            "regular unleaded": ["essence", "gasoline", "regular"],
            "premium unleaded": ["essence premium", "premium"]
        }
        
        self.use_case_keywords = {
            "économique": ["économique", "economic", "pas cher", "cheap", "budget"],
            "city": ["ville", "city", "urbain", "urban"],
            "family": ["familiale", "family", "famille"],
            "sport": ["sportive", "sport", "sporty", "performance"],
            "outdoor": ["plein air", "outdoor", "aventure", "adventure"],
            "luxury": ["luxe", "luxury", "premium"],
            "commute": ["quotidien", "commute", "travail", "work"]
        }
    
    def extract_criteria(self, text: str) -> Dict:
        """
        Extract recommendation criteria from user text
        
        Args:
            text: User input text
        
        Returns:
            Dictionary of extracted criteria
        """
        criteria = {}
        text_lower = text.lower()
        
        # Extract price
        for pattern, key in self.price_patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                # ✅ AMÉLIORÉ: Gérer les espaces et virgules dans les nombres
                price_str = match.group(1).replace(' ', '').replace(',', '')
                try:
                    criteria[key] = float(price_str)
                    logger.debug(f"Extracted {key}: {criteria[key]}")
                    break
                except ValueError:
                    logger.warning(f"Could not parse price: {match.group(1)}")
                    continue
        
        # Extract MPG
        for pattern, key in self.mpg_patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                criteria[key] = float(match.group(1))
                break
        
        # Extract horsepower
        for pattern, key in self.horsepower_patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                criteria[key] = float(match.group(1))
                break
        
        # Extract seats
        for pattern, key in self.seats_patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                criteria[key] = int(match.group(1))
                break
        
        # Extract category
        for category, keywords in self.category_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                criteria["category"] = category
                break
        
        # Extract fuel type
        for fuel_type, keywords in self.fuel_type_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                criteria["fuel_type"] = fuel_type
                break
        
        # Extract use cases
        use_cases = []
        for use_case, keywords in self.use_case_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                use_cases.append(use_case)
        if use_cases:
            criteria["use_cases"] = use_cases
        
        logger.debug(f"Extracted criteria from text: {criteria}")
        return criteria
    
    def extract_category_from_text(self, text: str) -> Optional[str]:
        """
        Extract recommendation category from text (for backward compatibility)
        
        Args:
            text: User input text
        
        Returns:
            Category name or None
        """
        text_lower = text.lower()
        
        category_mapping = {
            "fuel_efficiency": ["économique", "economic", "pas cher", "cheap", "consommation", "fuel efficiency"],
            "performance": ["sportive", "sport", "sporty", "performance", "rapide", "fast", "puissante", "powerful"],
            "family": ["familiale", "family", "famille", "grande", "spacieuse", "spacious"],
            "eco_friendly": ["écologique", "eco", "éco", "hybride", "hybrid", "électrique", "electric", "green"]
        }
        
        for category, keywords in category_mapping.items():
            if any(keyword in text_lower for keyword in keywords):
                return category
        
        return None
    
    # AJOUTER : Extraction de caractéristiques avancées
    def extract_advanced_features(self, text):
       """Extrait des préférences avancées"""
       features = {
            "has_sunroof": "toit ouvrant" in text.lower(),
            "has_leather": "cuir" in text.lower(),
            "has_navigation": "gps" in text.lower() or "navigation" in text.lower(),
            "automatic_transmission": "automatique" in text.lower()
    }

