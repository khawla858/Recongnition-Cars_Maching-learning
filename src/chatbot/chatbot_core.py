"""
Core chatbot implementation - Modular architecture
"""
from typing import Dict, Optional, Any
from pathlib import Path
from src.chatbot.router import ChatbotRouter
from src.chatbot.conversation_context import ConversationContext
from src.logger import setup_logger
from app.database import DatabaseManager
import time

logger = setup_logger(__name__)

class CarRecognitionChatbot:
    """Core chatbot for car recognition system - Modular architecture"""
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None, max_history: int = 10):
        """
        Initialize chatbot with modular architecture
        
        Args:
            db_manager: Optional database manager for storing conversations
            max_history: Maximum number of messages to keep in context history
        """
        self.db_manager = db_manager
        
        # Initialize conversation context management system
        self.context_manager = ConversationContext(max_history=max_history)
        
        # Initialize router with context (handlers are created by router)
        self.router = ChatbotRouter(context=self.context_manager.get_context_for_handler())
        
        # Performance metrics
        self.message_count = 0
        self.total_response_time = 0.0
        self.successful_messages = 0
        
        logger.info("CarRecognitionChatbot initialized with modular architecture and context management")
    
    def process_message(self, user_message: str, image_path: Optional[Path] = None) -> Dict:
        """
        Process user message and generate response using modular handlers
        
        Args:
            user_message: User input text
            image_path: Optional path to image file
        
        Returns:
            Chatbot response dictionary
        """
        start_time = time.time()
        self.message_count += 1
        
        try:
            # Check if this is a follow-up question (use context)
            is_follow_up = self.context_manager.is_follow_up_question()
            
            # Update router with latest context
            self.router.update_context(self.context_manager.get_context_for_handler())
            
            # Route message to determine intent and find handler
            routing = self.router.route_message(user_message)
            intent = routing["intent"]
            entities = routing["entities"]
            handler = routing["handler"]
            
            # If follow-up and missing entities, try to use context
            if is_follow_up and not entities.get("brands") and self.context_manager.get_brand():
                entities["brands"] = [self.context_manager.get_brand()]
            if is_follow_up and not entities.get("models") and self.context_manager.get_model():
                entities["models"] = [self.context_manager.get_model()]
            
            # Let handler process the message
            handler_result = handler.handle(
                intent=intent,
                entities=entities,
                user_message=user_message,
                image_path=image_path
            )
            
            response = handler_result.get("response", 
                "Je ne suis pas sûr de comprendre. Pouvez-vous reformuler votre question ?")
            
            # Update conversation context with this message
            self.context_manager.update_from_message(
                intent=intent,
                entities=entities,
                user_message=user_message,
                bot_response=response
            )
            
            # Extract entities used for context update
            if "entities_used" in handler_result:
                entities_used = handler_result["entities_used"]
                if "brand" in entities_used:
                    new_brand = entities_used["brand"]
                    old_brand = self.context_manager.context.get("last_brand")
                    # If brand changed, clear the model (model belongs to old brand)
                    if old_brand and old_brand != new_brand:
                        self.context_manager.context["last_model"] = None
                        logger.debug(f"Brand changed from {old_brand} to {new_brand}, cleared model from context")
                    self.context_manager.context["last_brand"] = new_brand
                if "model" in entities_used:
                    self.context_manager.context["last_model"] = entities_used["model"]
            
            # Handle clarification requests
            if handler_result.get("needs_clarification"):
                self.context_manager.set_conversation_state("waiting_clarification")
                # Set pending entities if handler specified them
                if "required_entities" in handler_result:
                    self.context_manager.set_pending_entities(handler_result["required_entities"])
            else:
                self.context_manager.clear_pending_entities()
            
            # Store in database if available
            if self.db_manager:
                self.db_manager.insert_chat(user_message, response, intent)
            
            # Update metrics
            response_time = time.time() - start_time
            self.total_response_time += response_time
            self.successful_messages += 1
            
            return {
                "success": True,
                "response": response,
                "intent": intent,
                "entities": entities,
                "confidence": handler_result.get("confidence", 0.5),
                "needs_clarification": handler_result.get("needs_clarification", False),
                "conversation_state": self.context_manager.get_conversation_state(),
                "is_follow_up": is_follow_up,
                "response_time": round(response_time, 3)
            }
        
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            
            # Update metrics (failure)
            response_time = time.time() - start_time
            self.total_response_time += response_time
            
            return {
                "success": False,
                "response": f"Une erreur s'est produite : {str(e)}",
                "intent": "error",
                "response_time": round(response_time, 3)
            }
    
    def process_image(self, uploaded_file) -> Dict:
        """
        Process uploaded image file
        
        Args:
            uploaded_file: Uploaded file object from Streamlit
        
        Returns:
            Response dictionary
        """
        start_time = time.time()
        self.message_count += 1
        
        try:
            # Save uploaded file temporarily
            temp_dir = Path("temp")
            temp_dir.mkdir(exist_ok=True)
            
            temp_path = temp_dir / uploaded_file.name
            
            # Save uploaded file
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            # Update router context for image analysis
            self.router.update_context(self.context_manager.get_context_for_handler())
            
            # Route with image_analysis intent
            routing = self.router.route_message("analyser cette image")
            handler = routing["handler"]
            
            # Let handler process the image
            handler_result = handler.handle(
                intent="image_analysis",
                entities={},
                user_message="analyser cette image",
                image_path=temp_path
            )
            
            response = handler_result.get("response", 
                "✅ Image analysée avec succès.")
            
            # Update conversation context
            self.context_manager.update_from_message(
                intent="image_analysis",
                entities={},
                user_message="analyser cette image",
                bot_response=response
            )
            
            # Store in database if available
            if self.db_manager:
                self.db_manager.insert_chat(
                    "📸 Image téléchargée", 
                    response, 
                    "image_analysis"
                )
            
            # Clean up temp file
            temp_path.unlink(missing_ok=True)
            
            # Update metrics
            response_time = time.time() - start_time
            self.total_response_time += response_time
            self.successful_messages += 1
            
            return {
                "success": True,
                "response": response,
                "intent": "image_analysis",
                "confidence": handler_result.get("confidence", 0.9),
                "response_time": round(response_time, 3)
            }
            
        except Exception as e:
            logger.error(f"Error processing image: {e}", exc_info=True)
            
            # Update metrics (failure)
            response_time = time.time() - start_time
            self.total_response_time += response_time
            
            return {
                "success": False,
                "response": f"Une erreur s'est produite lors de l'analyse de l'image : {str(e)}",
                "intent": "error",
                "response_time": round(response_time, 3)
            }
    
    def get_context(self) -> Dict[str, Any]:
        """
        Get current conversation context
        
        Returns:
            Current conversation context dictionary
        """
        return self.context_manager.get_context_for_handler()
    
    def get_context_summary(self) -> Dict[str, Any]:
        """
        Get conversation summary
        
        Returns:
            Summary of conversation
        """
        return self.context_manager.get_conversation_summary()
    
    def clear_context(self):
        """Clear conversation context (start fresh)"""
        self.context_manager.clear()
        self.router.update_context(self.context_manager.get_context_for_handler())
        logger.info("Conversation context cleared")
    
    def get_recent_messages(self, n: int = 5) -> list:
        """
        Get recent conversation messages
        
        Args:
            n: Number of messages to retrieve
        
        Returns:
            List of recent messages
        """
        return self.context_manager.get_recent_messages(n)
    
    def get_performance_metrics(self):
        """Retourne les métriques du chatbot"""
        avg_response_time = 0
        if self.message_count > 0:
            avg_response_time = self.total_response_time / self.message_count
        
        success_rate = 0
        if self.message_count > 0:
            success_rate = (self.successful_messages / self.message_count) * 100
        
        return {
            "messages_processed": self.message_count,
            "avg_response_time": round(avg_response_time, 3),
            "success_rate": round(success_rate, 1),
            "total_processing_time": round(self.total_response_time, 3),
            "successful_messages": self.successful_messages,
            "failed_messages": self.message_count - self.successful_messages
        }
    
    def reset_metrics(self):
        """Réinitialise les métriques de performance"""
        self.message_count = 0
        self.total_response_time = 0.0
        self.successful_messages = 0
        logger.info("Performance metrics reset")
    
    def get_conversation_stats(self):
        """Obtenir les statistiques de la conversation actuelle"""
        return {
            "total_messages": len(self.context_manager.message_history),
            "current_state": self.context_manager.get_conversation_state(),
            "has_context": bool(self.context_manager.get_brand() or self.context_manager.get_model()),
            "last_brand": self.context_manager.get_brand(),
            "last_model": self.context_manager.get_model(),
            "pending_clarification": bool(self.context_manager.get_pending_entities())
        }