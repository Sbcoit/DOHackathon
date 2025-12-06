from groq import Groq
from backend.config import settings
from backend.models.schemas import AgentAction
from typing import Dict, List, Optional
import httpx


class RepoAgent:
    """Repo-defined agent for executing actions (Groq-powered)"""
    
    def __init__(self):
        self.client = Groq(api_key=settings.groq_api_key)
        self.base_url = "http://localhost:8000"  # Backend base URL
    
    async def execute_action(
        self,
        action: AgentAction,
        listings: List[Dict]
    ) -> Dict:
        """
        Execute an action instruction from the Gradient AI agent.
        
        Args:
            action: AgentAction with action to execute
            listings: List of listings for reference
        
        Returns:
            Dict with execution result
        """
        
        action_type = action.action.lower()
        
        if action_type == "sendoffer":
            return await self.send_offer(action, listings)
        elif action_type == "counteroffer":
            return await self.counter_offer(action, listings)
        elif action_type == "accept":
            return await self.accept_offer(action, listings)
        elif action_type == "reject":
            return await self.reject_listing(action, listings)
        elif action_type == "selectbestdeal":
            return {"status": "success", "message": "Best deal selection initiated"}
        else:
            raise ValueError(f"Unknown action: {action.action}")
    
    async def send_offer(
        self,
        action: AgentAction,
        listings: List[Dict]
    ) -> Dict:
        """Send an offer to a seller"""
        
        listing_id = action.listing_id
        if not listing_id:
            # Find listing by seller_id if listing_id not provided
            for listing in listings:
                if listing.get("seller_id") == action.seller_id:
                    listing_id = listing.get("id")
                    break
        
        if not listing_id or not action.offer_price:
            return {
                "status": "error",
                "message": "Missing listing_id or offer_price"
            }
        
        # Call mini eBay API to submit offer (uses query parameters, not JSON body)
        print(f"[RepoAgent] Sending offer to listing {listing_id}: ${action.offer_price:.2f}")
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/api/mini-ebay/listings/{listing_id}/offer",
                    params={
                        "offer_price": action.offer_price,
                        "message": action.reasoning or f"Offer of ${action.offer_price:.2f}"
                    }
                )
                
                print(f"[RepoAgent] API response status: {response.status_code}")
                
                if response.status_code != 200:
                    error_text = response.text[:500] if hasattr(response, 'text') else "Unknown error"
                    raise RuntimeError(f"API call failed: {response.status_code} - {error_text}")
                
                seller_response = response.json()
                print(f"[RepoAgent] Seller response: {seller_response}")
                
                return {
                    "status": "success",
                    "listing_id": listing_id,
                    "offer_price": action.offer_price,
                    "seller_response": seller_response,
                    "message": f"Offer sent: ${action.offer_price:.2f}"
                }
            except Exception as e:
                print(f"[RepoAgent] Error calling mini-eBay API: {str(e)}")
                import traceback
                traceback.print_exc()
                raise
    
    async def counter_offer(
        self,
        action: AgentAction,
        listings: List[Dict]
    ) -> Dict:
        """Send a counter-offer to a seller"""
        # Similar to send_offer but for counter-offers
        return await self.send_offer(action, listings)
    
    async def accept_offer(
        self,
        action: AgentAction,
        listings: List[Dict]
    ) -> Dict:
        """Accept a seller's offer"""
        
        listing_id = action.listing_id
        if not listing_id and action.seller_id:
            for listing in listings:
                if listing.get("seller_id") == action.seller_id:
                    listing_id = listing.get("id")
                    break
        
        return {
            "status": "success",
            "listing_id": listing_id,
            "message": "Offer accepted by agent",
            "reasoning": action.reasoning
        }
    
    async def reject_listing(
        self,
        action: AgentAction,
        listings: List[Dict]
    ) -> Dict:
        """Reject a listing and stop negotiating"""
        
        listing_id = action.listing_id
        if not listing_id and action.seller_id:
            for listing in listings:
                if listing.get("seller_id") == action.seller_id:
                    listing_id = listing.get("id")
                    break
        
        return {
            "status": "success",
            "listing_id": listing_id,
            "message": "Listing rejected by agent",
            "reasoning": action.reasoning
        }
    
    async def get_seller_response(
        self,
        listing_id: str
    ) -> Dict:
        """Get conversation history for a listing"""
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/mini-ebay/listings/{listing_id}/conversation"
            )
            
            if response.status_code != 200:
                raise RuntimeError(f"Failed to get conversation: {response.status_code}")
            
            return response.json()
    
    def log_conversation(
        self,
        listing_id: str,
        message: str,
        sender_type: str = "agent",
        offer_price: Optional[float] = None
    ) -> Dict:
        """Log a conversation message (for database persistence)"""
        # This will be handled by the negotiation service
        return {
            "status": "logged",
            "listing_id": listing_id,
            "message": message,
            "sender_type": sender_type,
            "offer_price": offer_price
        }
