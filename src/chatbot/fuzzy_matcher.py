"""
Fuzzy matching for handling spelling errors - MANQUANT DANS VOTRE STRUCTURE
"""
import difflib
from typing import List, Tuple, Optional
from src.logger import setup_logger

logger = setup_logger(__name__)

class FuzzyMatcher:
    """Handle spelling errors and variations in brand/model names"""
    
    def __init__(self):
        # Common misspellings and variations
        self.common_variations = {
            "toyota": ["toyota", "toy", "toyo", "toyta", "toyyota", "toyota"],
            "bmw": ["bmw", "bm", "b m w", "béhème", "bimmer"],
            "mercedes": ["mercedes", "mercedez", "mercédès", "merco", "mercedes-benz"],
            "volkswagen": ["volkswagen", "vw", "volks", "volkzwagen", "volksvagen"],
            "renault": ["renault", "reno", "renaut", "renaul", "renualt"],
            "peugeot": ["peugeot", "peugot", "peugeo", "peugoe"],
            "citroen": ["citroen", "citroën", "citreon", "citron"],
            "honda": ["honda", "honda", "hond"],
            "ford": ["ford", "frod", "for"],
            "audi": ["audi", "audy", "audi"],
        }
        
        # Model variations
        self.model_variations = {
            "corolla": ["corolla", "corola", "corrola", "corolla hybrid"],
            "civic": ["civic", "civik", "civique"],
            "golf": ["golf", "golf 7", "golf 8", "golf gti"],
            "clio": ["clio", "clio 4", "clio 5", "clio rs"],
            "308": ["308", "308 sw", "308 gti"],
        }
    
    def fuzzy_match(self, query: str, candidates: List[str], threshold: float = 0.7) -> Optional[Tuple[str, float]]:
        """
        Find best fuzzy match for a query
        """
        if not query or not candidates:
            return None
            
        query_lower = query.lower().strip()
        
        # 1. Exact match
        if query_lower in candidates:
            return query_lower, 1.0
        
        # 2. Check known variations
        for candidate in candidates:
            candidate_lower = candidate.lower()
            
            # Check if candidate has known variations
            if candidate_lower in self.common_variations:
                variations = self.common_variations[candidate_lower]
                if query_lower in variations:
                    return candidate_lower, 0.9
            
            # Check if query is a known variation of candidate
            if query_lower in self.common_variations:
                variations = self.common_variations[query_lower]
                if candidate_lower in variations:
                    return candidate_lower, 0.9
        
        # 3. Fuzzy matching with difflib
        best_match = None
        best_score = 0.0
        
        for candidate in candidates:
            candidate_lower = candidate.lower()
            
            # Calculate similarity
            similarity = difflib.SequenceMatcher(
                None, query_lower, candidate_lower
            ).ratio()
            
            # Bonus for same starting letter
            if query_lower and candidate_lower and query_lower[0] == candidate_lower[0]:
                similarity += 0.1
                similarity = min(similarity, 1.0)  # Cap at 1.0
            
            if similarity > best_score:
                best_score = similarity
                best_match = candidate
        
        if best_match and best_score >= threshold:
            logger.debug(f"Fuzzy matched '{query}' -> '{best_match}' (score: {best_score:.2f})")
            return best_match, best_score
        
        return None
    
    def find_best_match(self, query: str, candidates: List[str], threshold: float = 0.7) -> Optional[Tuple[str, float]]:
        """Alias for fuzzy_match"""
        return self.fuzzy_match(query, candidates, threshold)

# Singleton instance
_fuzzy_matcher_instance = None

def get_fuzzy_matcher() -> FuzzyMatcher:
    """Get singleton instance"""
    global _fuzzy_matcher_instance
    if _fuzzy_matcher_instance is None:
        _fuzzy_matcher_instance = FuzzyMatcher()
    return _fuzzy_matcher_instance

# Convenience functions
def fuzzy_match_brand(query: str, brands: List[str]) -> Optional[str]:
    """Fuzzy match for car brands"""
    matcher = get_fuzzy_matcher()
    result = matcher.fuzzy_match(query, brands)
    return result[0] if result else None

def find_best_match(query: str, candidates: List[str], threshold: float = 0.7) -> Optional[Tuple[str, float]]:
    """Find best match with similarity score"""
    matcher = get_fuzzy_matcher()
    return matcher.fuzzy_match(query, candidates, threshold)