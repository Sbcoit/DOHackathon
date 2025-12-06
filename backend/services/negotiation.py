from backend.agents.gradient_agent import GradientAgent
from backend.agents.repo_agent import RepoAgent
from backend.models.database import get_db_engine, get_session_maker, Negotiation, Conversation, Message, Listing
from backend.config import settings
from typing import List, Dict, Optional, Callable, Awaitable, Callable, Awaitable
from datetime import datetime
from sqlalchemy.orm import Session
import asyncio

# Lazy initialization - only create agents when needed
_gradient_agent = None
_repo_agent = None

# Broadcast function for real-time updates (set by main.py)
_broadcast_update: Optional[Callable[[int, Dict], Awaitable[None]]] = None

def get_gradient_agent():
    global _gradient_agent
    if _gradient_agent is None:
        _gradient_agent = GradientAgent()
    return _gradient_agent

def get_repo_agent():
    global _repo_agent
    if _repo_agent is None:
        _repo_agent = RepoAgent()
    return _repo_agent

def set_broadcast_function(broadcast_fn: Callable[[int, Dict], Awaitable[None]]):
    """Set the broadcast function for real-time updates"""
    global _broadcast_update
    _broadcast_update = broadcast_fn


async def start_negotiation(
    negotiation_id: int,
    listing_ids: List[str]
) -> Dict:
    """
    Start multi-round negotiation for given listings.
    
    This orchestrates the negotiation loop:
    1. Get context (listings + history)
    2. Call Gradient agent for reasoning
    3. Execute action via repo agent
    4. Get seller response
    5. Update conversation logs
    6. Check stop conditions
    """
    
    from backend.models.database import get_db_engine, get_session_maker
    from backend.config import settings
    
    engine = get_db_engine(settings.database_url)
    SessionLocal = get_session_maker(engine)
    db = SessionLocal()
    
    try:
        # Get listings from database or mini eBay
        listings = []
        for listing_id in listing_ids:
            # Try to get from database first
            listing = db.query(Listing).filter(Listing.id == listing_id).first()
            if listing:
                listings.append({
                    "id": listing.id,
                    "item_name": listing.item_name,
                    "seller_id": listing.seller_id,
                    "seller_name": listing.seller_name,
                    "seller_personality": listing.seller_personality,
                    "initial_price": listing.initial_price,
                    "condition": listing.condition,
                    "shipping_cost": listing.shipping_cost,
                    "free_shipping": listing.free_shipping,
                    "description": listing.description
                })
        
        if not listings:
            db.close()
            return {
                "status": "error",
                "message": "No listings found"
            }
        
        # Update negotiation status
        negotiation = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
        if negotiation:
            negotiation.status = "negotiating"
            db.commit()
        
        # Get or create conversations for each listing
        conversation_map = {}
        for listing_id in listing_ids:
            conversation = db.query(Conversation).filter(
                Conversation.negotiation_id == negotiation_id,
                Conversation.listing_id == listing_id
            ).first()
            
            if not conversation:
                conversation = Conversation(
                    negotiation_id=negotiation_id,
                    listing_id=listing_id
                )
                db.add(conversation)
                db.commit()
                db.refresh(conversation)
            
            conversation_map[listing_id] = conversation
        
        # Negotiation loop
        max_rounds = 5
        negotiation_round = 0
        
        while negotiation_round < max_rounds:
            negotiation_round += 1
            
            # Build conversation history
            conversation_history = {}
            for listing_id, conversation in conversation_map.items():
                messages = db.query(Message).filter(
                    Message.conversation_id == conversation.id
                ).order_by(Message.created_at).all()
                
                conversation_history[listing_id] = [
                    {
                        "sender": msg.sender_type,
                        "content": msg.content,
                        "offer_price": msg.offer_price,
                        "accepted": msg.message_metadata.get("accepted") if msg.message_metadata else None
                    }
                    for msg in messages
                ]
            
            # Get action from Gradient agent
            print(f"[Negotiation] Round {negotiation_round}: Getting action from Gradient agent...")
            print(f"[Negotiation] Listings: {len(listings)}")
            print(f"[Negotiation] Conversation history keys: {list(conversation_history.keys())}")
            
            try:
                gradient_agent = get_gradient_agent()
                action_result = gradient_agent.get_action(
                    listings=listings,
                    conversation_history=conversation_history,
                    negotiation_round=negotiation_round,
                    max_rounds=max_rounds
                )
                
                # Handle both single action and list of actions
                if isinstance(action_result, list):
                    actions = action_result
                    print(f"[Negotiation] Got {len(actions)} actions to process in parallel")
                else:
                    actions = [action_result]
                    print(f"[Negotiation] Got single action: {action_result.action}")
                
            except Exception as e:
                print(f"[Negotiation] ERROR getting action from Gradient agent: {str(e)}")
                import traceback
                traceback.print_exc()
                raise
            
            # Check if any action is selectBestDeal
            if any(a.action.lower() == "selectbestdeal" for a in actions):
                print(f"[Negotiation] Best deal selection requested, breaking negotiation loop")
                break
            
            # Process all actions in parallel
            async def process_single_action(action):
                """Process a single action and return the result"""
                action_listing_id = getattr(action, 'listing_id', None)
                action_seller_id = getattr(action, 'seller_id', None)
                action_type = getattr(action, 'action', 'unknown')
                action_reasoning = getattr(action, 'reasoning', 'No reasoning provided')
                action_offer_price = getattr(action, 'offer_price', None)
                
                # If listing_id is not provided, try to find it by seller_id
                if not action_listing_id and action_seller_id:
                    print(f"[Negotiation] listing_id not provided, searching by seller_id: {action_seller_id}")
                    for listing in listings:
                        if listing.get("seller_id") == action_seller_id:
                            action_listing_id = listing.get("id")
                            print(f"[Negotiation] Found listing_id {action_listing_id} for seller_id {action_seller_id}")
                            action.listing_id = action_listing_id
                            break
                    
                    if not action_listing_id:
                        raise ValueError(f"Could not find listing_id for seller_id: {action_seller_id}")
                
                if not action_listing_id or action_listing_id not in conversation_map:
                    raise ValueError(f"Invalid listing_id in action: {action_listing_id}. Must be one of {list(conversation_map.keys())}")
                
                conversation = conversation_map[action_listing_id]
                
                # Log agent message - make it conversational
                from backend.config import settings
                agent_name = settings.agent_name
                
                # Generate natural, conversational messages based on action type
                if action_type == "sendOffer":
                    variations = [
                        f"Hi there! I'm interested in your listing. Would you consider ${action_offer_price:.2f}?",
                        f"Hey! I'd like to offer ${action_offer_price:.2f} for this. What do you think?",
                        f"Hi! I'm interested in making a deal. Could we do ${action_offer_price:.2f}?",
                        f"Hey there! Would ${action_offer_price:.2f} work for you?",
                    ]
                    import random
                    message_content = random.choice(variations)
                elif action_type == "counterOffer":
                    variations = [
                        f"Thanks for getting back to me! How about ${action_offer_price:.2f}? I think that's a fair price.",
                        f"I appreciate your response. Could we meet at ${action_offer_price:.2f}?",
                        f"Thanks! I was thinking more along the lines of ${action_offer_price:.2f}. Does that work?",
                        f"I see where you're coming from. What if we did ${action_offer_price:.2f} instead?",
                    ]
                    import random
                    message_content = random.choice(variations)
                elif action_type == "accept":
                    variations = [
                        f"Sounds good! I accept your offer. Let's make this happen!",
                        f"Perfect! I'm happy with that. Let's proceed with the deal.",
                        f"Deal! I accept. Looking forward to completing this transaction.",
                        f"Great! I'm in. Let's finalize this deal.",
                    ]
                    import random
                    message_content = random.choice(variations)
                elif action_type == "reject":
                    variations = [
                        f"Thanks for your time, but I'll have to pass on this one.",
                        f"I appreciate the offer, but I don't think this will work for me.",
                        f"Thanks anyway, but I'm going to look elsewhere.",
                        f"I'll have to decline, but thanks for working with me.",
                    ]
                    import random
                    message_content = random.choice(variations)
                else:
                    message_content = f"{action_reasoning}"
                
                message = Message(
                    conversation_id=conversation.id,
                    sender_type="agent",
                    content=message_content,
                    offer_price=action_offer_price,
                    message_metadata={"reasoning": action_reasoning, "action": action_type, "agent_name": agent_name}
                )
                db.add(message)
                db.commit()
                db.refresh(message)
                
                # Broadcast update
                if _broadcast_update:
                    asyncio.create_task(_broadcast_update(
                        negotiation_id,
                        {
                            'type': 'message',
                            'message': {
                                'id': message.id,
                                'conversation_id': conversation.id,
                                'listing_id': action_listing_id,
                                'sender_type': 'agent',
                                'content': message.content,
                                'offer_price': float(message.offer_price) if message.offer_price else None,
                                'metadata': message.message_metadata,
                                'created_at': message.created_at.isoformat() if message.created_at else None
                            }
                        }
                    ))
                
                # Execute action via repo agent
                repo_agent = get_repo_agent()
                print(f"[Negotiation] Executing action: {action.action} with listing_id: {action_listing_id}, seller_id: {action_seller_id}")
                execution_result = await repo_agent.execute_action(action, listings)
                print(f"[Negotiation] Execution result status: {execution_result.get('status')}")
                
                if execution_result.get("status") != "success":
                    raise RuntimeError(f"Action execution failed: {execution_result.get('message', 'Unknown error')}")
                
                if not execution_result.get("seller_response"):
                    raise ValueError("No seller response received from action execution")
                
                seller_response = execution_result["seller_response"]
                print(f"[Negotiation] Seller response received: accepted={seller_response.get('accepted')}, counter_offer={seller_response.get('counter_offer')}, message={seller_response.get('message', '')[:100]}")
                
                listing_id = execution_result.get("listing_id") or action_listing_id
                
                if not listing_id or listing_id not in conversation_map:
                    raise ValueError(f"Invalid listing_id in execution result: {listing_id}")
                
                conversation = conversation_map[listing_id]
                
                # Log seller response
                seller_msg = Message(
                    conversation_id=conversation.id,
                    sender_type="seller",
                    content=seller_response.get("message", "No message from seller"),
                    offer_price=seller_response.get("counter_offer"),
                    message_metadata={
                        "accepted": seller_response.get("accepted"),
                        "concessions": seller_response.get("concessions")
                    }
                )
                db.add(seller_msg)
                db.commit()
                db.refresh(seller_msg)
                
                # Broadcast update
                if _broadcast_update:
                    asyncio.create_task(_broadcast_update(
                        negotiation_id,
                        {
                            'type': 'message',
                            'message': {
                                'id': seller_msg.id,
                                'conversation_id': conversation.id,
                                'listing_id': listing_id,
                                'sender_type': 'seller',
                                'content': seller_msg.content,
                                'offer_price': float(seller_msg.offer_price) if seller_msg.offer_price else None,
                                'metadata': seller_msg.message_metadata,
                                'created_at': seller_msg.created_at.isoformat() if seller_msg.created_at else None
                            }
                        }
                    ))
                
                return {"listing_id": listing_id, "seller_response": seller_response}
            
            # Process all actions in parallel
            results = await asyncio.gather(*[process_single_action(action) for action in actions])
            print(f"[Negotiation] Completed {len(results)} parallel actions")
            
            # Check if any deal was accepted - if so, trigger best deal selection
            any_accepted = False
            for result in results:
                seller_response = result.get("seller_response", {})
                if seller_response.get("accepted"):
                    any_accepted = True
                    print(f"[Negotiation] Deal accepted! Triggering best deal selection.")
                    break
            
            # Also check if agent accepted any deal
            for action in actions:
                if action.action.lower() == "accept":
                    any_accepted = True
                    print(f"[Negotiation] Agent accepted a deal! Triggering best deal selection.")
                    break
            
            # If a deal was accepted, break and select best deal
            if any_accepted:
                print(f"[Negotiation] Deal accepted, breaking negotiation loop to select best deal")
                break
            
            # Small delay between rounds
            await asyncio.sleep(1)
        
        # Select best deal
        final_conversation_history = {}
        for listing_id, conversation in conversation_map.items():
            messages = db.query(Message).filter(
                Message.conversation_id == conversation.id
            ).order_by(Message.created_at).all()
            
            final_conversation_history[listing_id] = [
                {
                    "sender": msg.sender_type,
                    "content": msg.content,
                    "offer_price": msg.offer_price,
                    "accepted": msg.message_metadata.get("accepted") if msg.message_metadata else None
                }
                for msg in messages
            ]
        
        print(f"[Negotiation] Negotiation loop completed. Selecting best deal...")
        gradient_agent = get_gradient_agent()
        best_deal = gradient_agent.select_best_deal(listings, final_conversation_history)
        print(f"[Negotiation] Best deal selected: {best_deal}")
        
        # Validate best_deal has required fields
        if not best_deal or not best_deal.get("listing_id"):
            print(f"[Negotiation] ERROR: Best deal selection returned invalid data: {best_deal}")
            # Fallback: select the listing with the lowest total cost
            best_listing = None
            best_total = float('inf')
            for listing in listings:
                total = listing.get("initial_price", 0) + (0 if listing.get("free_shipping") else listing.get("shipping_cost", 0))
                if total < best_total:
                    best_total = total
                    best_listing = listing
            
            if best_listing:
                best_deal = {
                    "listing_id": best_listing.get("id"),
                    "price": best_listing.get("initial_price", 0),
                    "reasoning": f"Selected based on lowest total cost: ${best_total:.2f}"
                }
                print(f"[Negotiation] Using fallback best deal: {best_deal}")
        
        # Update negotiation with best deal
        if negotiation:
            negotiation.status = "completed"
            negotiation.best_deal_listing_id = best_deal.get("listing_id")
            negotiation.best_deal_price = best_deal.get("price")
            negotiation.best_deal_reasoning = best_deal.get("reasoning")
            negotiation.completed_at = datetime.utcnow()
            db.commit()
            print(f"[Negotiation] Negotiation marked as completed in database with best_deal_listing_id: {negotiation.best_deal_listing_id}")
            
            # Broadcast completion - use create_task since broadcast_update is async
            if _broadcast_update:
                print(f"[Negotiation] Broadcasting completion event...")
                try:
                    # Use create_task to fire and forget, but ensure it runs
                    await _broadcast_update(
                        negotiation_id,
                        {
                            'type': 'completed',
                            'negotiation_id': negotiation_id,
                            'best_deal': {
                                'listing_id': best_deal.get("listing_id"),
                                'price': best_deal.get("price"),
                                'reasoning': best_deal.get("reasoning")
                            }
                        }
                    )
                    print(f"[Negotiation] Completion event broadcast sent")
                except Exception as e:
                    print(f"[Negotiation] Error broadcasting completion: {str(e)}")
                    import traceback
                    traceback.print_exc()
        
        db.close()
        return {
            "status": "completed",
            "best_deal": best_deal,
            "negotiation_id": negotiation_id
        }
        
    except Exception as e:
        db.close()
        return {
            "status": "error",
            "message": f"Negotiation failed: {str(e)}"
        }
