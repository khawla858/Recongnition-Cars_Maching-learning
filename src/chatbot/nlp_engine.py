"""
Natural Language Processing engine for the chatbot
"""
import re
import json
from pathlib import Path
from typing import List, Dict, Tuple
from src.logger import setup_logger
from src.config import CAR_SPECS_DB

# Try to import fuzzy matcher for handling spelling errors
try:
    from src.chatbot.fuzzy_matcher import fuzzy_match_brand, find_best_match
    FUZZY_MATCHING_AVAILABLE = True
except ImportError:
    FUZZY_MATCHING_AVAILABLE = False

logger = setup_logger(__name__)

class NLPEngine:
    """Natural Language Processing engine"""
    
    def __init__(self):
        # Load car brands and models dynamically from car_specs.json
        self.entities = {
            "car_brands": [],
            "car_models": [],
            "issues": ["battery", "oil", "brakes", "transmission", "engine", "suspension",
                      "batterie", "huile", "frein", "freins", "transmission", "moteur"]
        }
        self._load_car_entities()
    
    def _load_car_entities(self):
        """Load car brands and models from car_specs.json"""
        try:
            if CAR_SPECS_DB.exists():
                with open(CAR_SPECS_DB, 'r', encoding='utf-8') as f:
                    specs_db = json.load(f)
                
                # Extract all brands (keys of the JSON)
                self.entities["car_brands"] = [brand.lower() for brand in specs_db.keys()]
                
                # Extract all models (keys of each brand's dictionary)
                all_models = []
                for brand_data in specs_db.values():
                    if isinstance(brand_data, dict):
                        for model in brand_data.keys():
                            all_models.append(model.lower())
                
                # Remove duplicates and sort
                self.entities["car_models"] = sorted(list(set(all_models)))
                logger.info(f"Loaded {len(self.entities['car_brands'])} brands and {len(self.entities['car_models'])} models from car_specs.json")
            else:
                # Fallback to static list if file doesn't exist
                logger.warning(f"car_specs.json not found at {CAR_SPECS_DB}, using fallback list")
                self.entities["car_brands"] = ["toyota", "honda", "bmw", "audi", "mercedes", "ferrari", "porsche", 
                                              "renault", "peugeot", "citroen", "opel", "volkswagen", "ford", 
                                              "nissan", "hyundai", "kia", "mazda", "subaru", "tesla", "volvo"]
                self.entities["car_models"] = ["corolla", "civic", "model 3", "a4", "c-class", "f430", "911",
                                              "clio", "megane", "308", "c3", "corsa", "golf", "focus"]
        except Exception as e:
            logger.error(f"Error loading car entities from car_specs.json: {e}")
            # Fallback to static list
            self.entities["car_brands"] = ["toyota", "honda", "bmw", "audi", "mercedes", "ferrari", "porsche", 
                                          "renault", "peugeot", "citroen", "opel", "volkswagen", "ford", 
                                          "nissan", "hyundai", "kia", "mazda", "subaru", "tesla", "volvo"]
            self.entities["car_models"] = ["corolla", "civic", "model 3", "a4", "c-class", "f430", "911",
                                          "clio", "megane", "308", "c3", "corsa", "golf", "focus"]
    
    def tokenize(self, text: str) -> List[str]:
        """Tokenize text into words"""
        # Simple tokenization - remove punctuation and split
        text = re.sub(r'[^\w\s]', '', text.lower())
        return text.split()
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extract named entities from text (French and English)"""
        text_lower = text.lower()
        tokens = self.tokenize(text)
        entities = {
            "brands": [],
            "models": [],
            "issues": []
        }
        
        # Common words to ignore (to avoid false positives)
        ignore_words = {"m", "a", "le", "la", "les", "un", "une", "de", "du", "des", 
                       "the", "a", "an", "is", "are", "was", "were", "be", "been",
                       "moi", "toi", "nous", "vous", "me", "you", "us", "them"}
        
        # Check for brands (can be in any case)
        # First try exact match, then fuzzy match for spelling errors
        exact_match_found = False
        for brand in self.entities["car_brands"]:
            # Use word boundary regex to avoid partial matches
            pattern = r'\b' + re.escape(brand) + r'\b'
            if re.search(pattern, text_lower):
                entities["brands"].append(brand.title())
                exact_match_found = True
        
        # If no exact match found, try fuzzy matching for spelling errors
        if not exact_match_found and FUZZY_MATCHING_AVAILABLE:
            # Extract potential brand words (3+ characters)
            words = re.findall(r'\b\w{3,}\b', text_lower)
            # Common words to ignore
            ignore_words = {"the", "and", "or", "but", "for", "with", "about", "what", "which", 
                           "le", "la", "les", "un", "une", "de", "du", "des", "sur", "pour",
                           "car", "voiture", "vehicle", "auto", "automobile"}
            
            for word in words:
                if word in ignore_words or word in self.entities["car_brands"]:
                    continue
                
                # Try fuzzy matching with 70% similarity threshold
                match = find_best_match(word, self.entities["car_brands"], threshold=0.7)
                if match:
                    matched_brand, similarity = match
                    logger.info(f"Fuzzy matched brand: '{word}' -> '{matched_brand}' (similarity: {similarity:.2%})")
                    entities["brands"].append(matched_brand.title())
                    break  # Only match one brand to avoid false positives
        
        # Check for models (use word boundaries and filter short/common words)
        for model in self.entities["car_models"]:
            # Skip if model is too short or is a common word
            if len(model) < 2 or model in ignore_words:
                continue
            # Use word boundary regex to avoid partial matches
            pattern = r'\b' + re.escape(model) + r'\b'
            if re.search(pattern, text_lower):
                entities["models"].append(model.title())
        
        # Check for issues (French and English)
        for issue in self.entities["issues"]:
            if issue in text_lower:
                entities["issues"].append(issue.title())
        
        # Remove duplicates while preserving order
        entities["brands"] = list(dict.fromkeys(entities["brands"]))
        entities["models"] = list(dict.fromkeys(entities["models"]))
        entities["issues"] = list(dict.fromkeys(entities["issues"]))
        
        return entities
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts using simple token matching"""
        tokens1 = set(self.tokenize(text1))
        tokens2 = set(self.tokenize(text2))
        
        if not tokens1 or not tokens2:
            return 0.0
        
        intersection = len(tokens1.intersection(tokens2))
        union = len(tokens1.union(tokens2))
        
        return intersection / union

    # AJOUTER : Fuzzy matching amélioré
    from difflib import SequenceMatcher

    def fuzzy_match_entity(self, text, entity_list):
      """Match flou pour gérer les fautes d'orthographe"""
      best_match = None
      best_ratio = 0
    
      for entity in entity_list:
        ratio = SequenceMatcher(None, text, entity).ratio()
        if ratio > best_ratio and ratio > 0.7:  # 70% de similarité
            best_ratio = ratio
            best_match = entity
    
      return best_match

# AJOUTER : Extraction de nombres (années, prix)
    def extract_numbers(self, text):
      """Extrait tous les nombres du texte"""
      import re
      return [int(num) for num in re.findall(r'\b\d+\b', text)]