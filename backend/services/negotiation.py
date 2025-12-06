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
        # Get listings from database or DealHub marketplace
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
            
            # Ensure only one action per listing (prevent duplicate messages)
            actions_by_listing = {}
            for action in actions:
                listing_id = getattr(action, 'listing_id', None)
                if listing_id:
                    if listing_id not in actions_by_listing:
                        actions_by_listing[listing_id] = action
                    else:
                        print(f"[Negotiation] WARNING: Multiple actions for listing {listing_id} in one round. Keeping first action only.")
            actions = list(actions_by_listing.values())
            print(f"[Negotiation] Filtered to {len(actions)} unique actions (one per listing)")
            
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
                
                # Generate agent message based on action type
                # For sendOffer/counterOffer: send message first, then get seller response
                # For accept: wait for seller response first, then send accept message
                
                if action_type == "accept":
                    # For accept actions, execute first to get seller response, then send accept message
                    repo_agent = get_repo_agent()
                    print(f"[Negotiation] Executing action: {action.action} with listing_id: {action_listing_id}, seller_id: {action_seller_id}")
                    execution_result = await repo_agent.execute_action(action, listings)
                    print(f"[Negotiation] Execution result status: {execution_result.get('status')}")
                    
                    if execution_result.get("status") != "success":
                        raise RuntimeError(f"Action execution failed: {execution_result.get('message', 'Unknown error')}")
                    
                    if not execution_result.get("seller_response"):
                        raise ValueError("No seller response received from action execution")
                    
                    seller_response = execution_result["seller_response"]
                    listing_id = execution_result.get("listing_id") or action_listing_id
                    
                    if not listing_id or listing_id not in conversation_map:
                        raise ValueError(f"Invalid listing_id in execution result: {listing_id}")
                    
                    conversation = conversation_map[listing_id]
                    
                    # Log seller response FIRST (before agent's accept message)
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
                    
                    # Broadcast seller response immediately
                    if _broadcast_update:
                        await _broadcast_update(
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
                        )
                    
                    # NOW generate accept message after seeing seller response
                    # Use the seller's counter-offer price (the price the agent is accepting)
                    accepted_price = seller_response.get("counter_offer") or action_offer_price
                    
                    if seller_response.get("accepted"):
                        variations = [
                            f"Sounds good! I accept your offer of ${accepted_price:.2f}. Let's make this happen!",
                            f"Perfect! I'm happy with ${accepted_price:.2f}. Let's proceed with the deal.",
                            f"Deal! I accept ${accepted_price:.2f}. Looking forward to completing this transaction.",
                            f"Great! I'm in at ${accepted_price:.2f}. Let's finalize this deal.",
                            f"Excellent! I accept your offer of ${accepted_price:.2f}. Ready to move forward!",
                            f"Perfect! I'm on board with ${accepted_price:.2f}. Let's complete this transaction.",
                        ]
                        import random
                        message_content = random.choice(variations)
                    else:
                        # Agent is accepting seller's counter-offer
                        variations = [
                            f"I accept your counter-offer of ${accepted_price:.2f}. Let's proceed!",
                            f"Perfect! I'll take it at ${accepted_price:.2f}. Deal!",
                            f"Great! ${accepted_price:.2f} works for me. Let's finalize this!",
                            f"Deal! I accept ${accepted_price:.2f}. Ready to move forward!",
                            f"Excellent! ${accepted_price:.2f} sounds good. Let's do it!",
                        ]
                        import random
                        message_content = random.choice(variations)
                    
                    agent_message = Message(
                        conversation_id=conversation.id,
                        sender_type="agent",
                        content=message_content,
                        offer_price=accepted_price,  # Use the accepted price
                        message_metadata={"reasoning": action_reasoning, "action": action_type, "agent_name": agent_name}
                    )
                    db.add(agent_message)
                    db.commit()
                    db.refresh(agent_message)
                    
                    # Broadcast agent accept message
                    if _broadcast_update:
                        await _broadcast_update(
                            negotiation_id,
                            {
                                'type': 'message',
                                'message': {
                                    'id': agent_message.id,
                                    'conversation_id': conversation.id,
                                    'listing_id': action_listing_id,
                                    'sender_type': 'agent',
                                    'content': agent_message.content,
                                    'offer_price': float(agent_message.offer_price) if agent_message.offer_price else None,
                                    'metadata': agent_message.message_metadata,
                                    'created_at': agent_message.created_at.isoformat() if agent_message.created_at else None
                                }
                            }
                        )
                else:
                    # For sendOffer, counterOffer, reject: send agent message first, then get seller response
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
                    
                    agent_message = Message(
                        conversation_id=conversation.id,
                        sender_type="agent",
                        content=message_content,
                        offer_price=action_offer_price,
                        message_metadata={"reasoning": action_reasoning, "action": action_type, "agent_name": agent_name}
                    )
                    db.add(agent_message)
                    db.commit()
                    db.refresh(agent_message)
                    
                    # Broadcast agent message immediately
                    if _broadcast_update:
                        await _broadcast_update(
                            negotiation_id,
                            {
                                'type': 'message',
                                'message': {
                                    'id': agent_message.id,
                                    'conversation_id': conversation.id,
                                    'listing_id': action_listing_id,
                                    'sender_type': 'agent',
                                    'content': agent_message.content,
                                    'offer_price': float(agent_message.offer_price) if agent_message.offer_price else None,
                                    'metadata': agent_message.message_metadata,
                                    'created_at': agent_message.created_at.isoformat() if agent_message.created_at else None
                                }
                            }
                        )
                    
                    # Execute action via repo agent to get seller response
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
                    
                    # Broadcast seller response immediately
                    if _broadcast_update:
                        await _broadcast_update(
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
                        )
                
                # If agent accepted and seller also accepted, add a final confirmation message
                if action_type == "accept" and seller_response.get("accepted"):
                    # Add a final confirmation message to conclude the conversation
                    confirmation_msg = Message(
                        conversation_id=conversation.id,
                        sender_type="agent",
                        content="Perfect! We're both in agreement. The deal is confirmed!",
                        offer_price=None,
                        message_metadata={"conclusion": "deal_confirmed", "final_price": seller_response.get("counter_offer")}
                    )
                    db.add(confirmation_msg)
                    db.commit()
                    db.refresh(confirmation_msg)
                    
                    # Broadcast confirmation
                    if _broadcast_update:
                        await _broadcast_update(
                            negotiation_id,
                            {
                                'type': 'message',
                                'message': {
                                    'id': confirmation_msg.id,
                                    'conversation_id': conversation.id,
                                    'listing_id': listing_id,
                                    'sender_type': 'agent',
                                    'content': confirmation_msg.content,
                                    'offer_price': None,
                                    'metadata': confirmation_msg.message_metadata,
                                    'created_at': confirmation_msg.created_at.isoformat() if confirmation_msg.created_at else None
                                }
                            }
                        )
                
                return {"listing_id": listing_id, "seller_response": seller_response}
            
            # Process all actions in parallel with error handling
            try:
                results = await asyncio.gather(*[process_single_action(action) for action in actions], return_exceptions=True)
                # Filter out exceptions and log them
                successful_results = []
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        print(f"[Negotiation] ERROR processing action {i}: {str(result)}")
                        import traceback
                        traceback.print_exc()
                    else:
                        successful_results.append(result)
                print(f"[Negotiation] Completed {len(successful_results)}/{len(actions)} parallel actions successfully")
            except Exception as e:
                print(f"[Negotiation] ERROR in parallel action processing: {str(e)}")
                import traceback
                traceback.print_exc()
                # Continue with negotiation even if some actions fail
                results = []
            
            # Check if conversations have reached conclusive ends
            # A conversation is conclusive if:
            # 1. Both agent and seller have accepted (mutual agreement)
            # 2. Agent has accepted a counter-offer
            # 3. Agent has rejected the listing
            # 4. Maximum rounds reached
            
            conclusive_listings = set()
            all_listings_conclusive = True
            
            for listing_id, conversation in conversation_map.items():
                # Get the last few messages to check conversation state
                messages = db.query(Message).filter(
                    Message.conversation_id == conversation.id
                ).order_by(Message.created_at.desc()).limit(6).all()
                
                if len(messages) < 2:
                    # Need at least 2 messages (agent + seller) for a conversation
                    all_listings_conclusive = False
                    print(f"[Negotiation] Listing {listing_id} has < 2 messages, not conclusive yet")
                    continue
                
                # Check last few messages for conclusive state
                last_msg = messages[0]
                second_last_msg = messages[1] if len(messages) > 1 else None
                third_last_msg = messages[2] if len(messages) > 2 else None
                
                print(f"[Negotiation] Checking {listing_id}: last_msg sender={last_msg.sender_type}, content={last_msg.content[:50] if last_msg.content else 'None'}...")
                
                # Check for mutual acceptance (both parties accepted)
                # Case 1: Seller accepted, agent accepted in previous message
                if last_msg.sender_type == "seller" and last_msg.message_metadata and last_msg.message_metadata.get("accepted"):
                    # Seller accepted, check if agent also accepted
                    if second_last_msg and second_last_msg.sender_type == "agent":
                        agent_content = second_last_msg.content.lower()
                        agent_metadata = second_last_msg.message_metadata or {}
                        # Check if agent's message indicates acceptance
                        if ("accept" in agent_content or "deal" in agent_content or "agree" in agent_content or 
                            agent_metadata.get("action") == "accept" or "conclusion" in agent_metadata):
                            conclusive_listings.add(listing_id)
                            print(f"[Negotiation] Listing {listing_id} has mutual acceptance (seller accepted, agent accepted) - conversation conclusive.")
                            continue
                
                # Case 2: Agent accepted - this is conclusive regardless of seller's response
                # When agent accepts a counter-offer, the deal is done
                if last_msg.sender_type == "agent":
                    agent_content = last_msg.content.lower()
                    agent_metadata = last_msg.message_metadata or {}
                    if ("accept" in agent_content or "deal" in agent_content or "agree" in agent_content or
                        agent_metadata.get("action") == "accept" or "conclusion" in agent_metadata):
                        # Agent accepted - this is conclusive (agent accepted seller's counter-offer)
                        conclusive_listings.add(listing_id)
                        print(f"[Negotiation] Listing {listing_id} - agent accepted offer - conversation conclusive.")
                        continue
                
                # Case 3: Check for final confirmation message (deal_confirmed)
                if last_msg.sender_type == "agent":
                    agent_metadata = last_msg.message_metadata or {}
                    if agent_metadata.get("conclusion") == "deal_confirmed":
                        conclusive_listings.add(listing_id)
                        print(f"[Negotiation] Listing {listing_id} has deal confirmation - conversation conclusive.")
                        continue
                
                # Check if agent rejected
                if last_msg.sender_type == "agent":
                    agent_content = last_msg.content.lower()
                    agent_metadata = last_msg.message_metadata or {}
                    if ("reject" in agent_content or "pass" in agent_content or "decline" in agent_content or
                        agent_metadata.get("action") == "reject"):
                        conclusive_listings.add(listing_id)
                        print(f"[Negotiation] Listing {listing_id} was rejected by agent - conversation conclusive.")
                        continue
                
                # If we get here, conversation is not conclusive yet
                all_listings_conclusive = False
                print(f"[Negotiation] Listing {listing_id} conversation still active.")
            
            # If all conversations are conclusive OR we've reached max rounds, conclude
            if all_listings_conclusive or negotiation_round >= max_rounds:
                if all_listings_conclusive:
                    print(f"[Negotiation] All conversations have reached conclusive ends. Concluding negotiation.")
                else:
                    print(f"[Negotiation] Maximum rounds ({max_rounds}) reached. Concluding negotiation.")
                    # Find the best (lowest) counter-offer from all active conversations
                    best_listing_id = None
                    best_price = None
                    best_total_cost = float('inf')
                    
                    for listing_id, conversation in conversation_map.items():
                        if listing_id not in conclusive_listings:
                            # Get the most recent seller counter-offer
                            messages = db.query(Message).filter(
                                Message.conversation_id == conversation.id
                            ).order_by(Message.created_at.desc()).limit(5).all()
                            
                            # Find the most recent seller counter-offer
                            counter_offer = None
                            for msg in messages:
                                if msg.sender_type == "seller" and msg.offer_price:
                                    counter_offer = float(msg.offer_price)
                                    break
                            
                            if counter_offer:
                                # Get listing to calculate total cost
                                listing = next((l for l in listings if l.get("id") == listing_id), None)
                                if listing:
                                    shipping = 0 if listing.get("free_shipping") else listing.get("shipping_cost", 0)
                                    total_cost = counter_offer + shipping
                                    
                                    if total_cost < best_total_cost:
                                        best_total_cost = total_cost
                                        best_price = counter_offer
                                        best_listing_id = listing_id
                    
                    # Mark all active conversations as concluded by max rounds
                    for listing_id, conversation in conversation_map.items():
                        if listing_id not in conclusive_listings:
                            # Get the most recent seller counter-offer
                            messages = db.query(Message).filter(
                                Message.conversation_id == conversation.id
                            ).order_by(Message.created_at.desc()).limit(5).all()
                            
                            # Find the most recent seller counter-offer
                            counter_offer = None
                            for msg in messages:
                                if msg.sender_type == "seller" and msg.offer_price:
                                    counter_offer = float(msg.offer_price)
                                    break
                            
                            if listing_id == best_listing_id and best_price:
                                # Agent accepts the best (lowest) counter-offer
                                import random
                                accept_variations = [
                                    f"Perfect! I accept your counter-offer of ${best_price:.2f}. Let's finalize this deal!",
                                    f"Deal! I accept ${best_price:.2f}. Looking forward to completing this transaction.",
                                    f"Great! I'm in at ${best_price:.2f}. Let's finalize this deal!",
                                    f"Excellent! I accept your offer of ${best_price:.2f}. Ready to move forward!",
                                    f"Sounds good! I accept ${best_price:.2f}. Let's make this happen!",
                                ]
                                conclusion_msg = Message(
                                    conversation_id=conversation.id,
                                    sender_type="agent",
                                    content=random.choice(accept_variations),
                                    offer_price=best_price,
                                    message_metadata={"action": "accept", "conclusion": "max_rounds_accept", "max_rounds": True, "best_deal": True}
                                )
                            else:
                                # For other conversations, reject or say we're going with a different deal
                                if counter_offer:
                                    conclusion_msg = Message(
                                        conversation_id=conversation.id,
                                        sender_type="agent",
                                        content=f"Thanks for negotiating! I've found a better deal elsewhere, so I'll be going with that one.",
                                        offer_price=None,
                                        message_metadata={"action": "reject", "conclusion": "max_rounds_reject", "max_rounds": True}
                                    )
                                else:
                                    conclusion_msg = Message(
                                        conversation_id=conversation.id,
                                        sender_type="agent",
                                        content="We've reached the maximum negotiation rounds. I'll be going with a different deal.",
                                        offer_price=None,
                                        message_metadata={"action": "reject", "conclusion": "max_rounds_reject", "max_rounds": True}
                                    )
                            
                            db.add(conclusion_msg)
                            db.commit()
                            db.refresh(conclusion_msg)
                            print(f"[Negotiation] Added conclusion message for {listing_id} due to max rounds")
                            
                            # Broadcast conclusion message
                            if _broadcast_update:
                                await _broadcast_update(
                                    negotiation_id,
                                    {
                                        'type': 'message',
                                        'message': {
                                            'id': conclusion_msg.id,
                                            'conversation_id': conversation.id,
                                            'listing_id': listing_id,
                                            'sender_type': 'agent',
                                            'content': conclusion_msg.content,
                                            'offer_price': float(conclusion_msg.offer_price) if conclusion_msg.offer_price else None,
                                            'metadata': conclusion_msg.message_metadata,
                                            'created_at': conclusion_msg.created_at.isoformat() if conclusion_msg.created_at else None
                                        }
                                    }
                                )
                break
            
            # Small delay between rounds
            await asyncio.sleep(1)
        
        # Select best deal - find lowest accepted price or lowest counter-offer
        final_conversation_history = {}
        accepted_deals = []  # Track accepted deals
        counter_offers = []  # Track best counter-offers
        
        for listing_id, conversation in conversation_map.items():
            messages = db.query(Message).filter(
                Message.conversation_id == conversation.id
            ).order_by(Message.created_at).all()
            
            # Find the best price from this conversation
            best_price = None
            is_accepted = False
            
            # Check if agent accepted - if so, use the price from the seller's counter-offer that agent accepted
            agent_accepted = False
            for i, msg in enumerate(reversed(messages)):  # Check most recent first
                if msg.sender_type == "agent":
                    metadata = msg.message_metadata or {}
                    content = (msg.content or "").lower()
                    # Check if agent accepted
                    if (metadata.get("action") == "accept" or 
                        "accept" in content or "deal" in content or "agree" in content):
                        agent_accepted = True
                        # Find the seller's counter-offer that came right before this agent accept message
                        # The seller message should be the one right before the agent's accept in chronological order
                        # Since we're iterating in reverse, look for the next seller message in the list
                        for j in range(i + 1, len(messages)):
                            seller_msg = list(reversed(messages))[j]
                            if seller_msg.sender_type == "seller" and seller_msg.offer_price:
                                best_price = float(seller_msg.offer_price)
                                is_accepted = True  # Agent accepted this counter-offer, so it's a deal
                                print(f"[Negotiation] Agent accepted seller's counter-offer of ${best_price} for {listing_id}")
                                break
                        # Fallback: if we can't find the exact seller message, use the most recent seller counter-offer
                        if not best_price:
                            for seller_msg in reversed(messages):
                                if seller_msg.sender_type == "seller" and seller_msg.offer_price:
                                    best_price = float(seller_msg.offer_price)
                                    is_accepted = True
                                    print(f"[Negotiation] Agent accepted (fallback to most recent seller counter-offer): ${best_price} for {listing_id}")
                                    break
                        if best_price:
                            break
            
            # If agent didn't accept, look for mutual acceptance (seller accepted agent's offer)
            if not is_accepted:
                for msg in reversed(messages):  # Check most recent first
                    metadata = msg.message_metadata or {}
                    if metadata.get("accepted") and msg.offer_price:
                        best_price = float(msg.offer_price)
                        is_accepted = True
                        print(f"[Negotiation] Found mutual acceptance at ${best_price} for {listing_id}")
                        break
            
            # If no acceptance, find the lowest counter-offer from seller (check all seller messages)
            if not best_price:
                for msg in reversed(messages):
                    if msg.sender_type == "seller" and msg.offer_price:
                        price = float(msg.offer_price)
                        if best_price is None or price < best_price:
                            best_price = price
                        # Don't break - check all seller messages to find the lowest
            
            # If still no price found, use the listing's initial price as fallback
            if not best_price:
                listing = next((l for l in listings if l.get("id") == listing_id), None)
                if listing:
                    best_price = float(listing.get("initial_price", 0))
                    print(f"[Negotiation] No price found in conversation for {listing_id}, using initial price: ${best_price}")
            
            # Get listing info
            listing = next((l for l in listings if l.get("id") == listing_id), None)
            if listing and best_price is not None:
                shipping = 0 if listing.get("free_shipping") else listing.get("shipping_cost", 0)
                total_cost = best_price + shipping
                
                if is_accepted:
                    accepted_deals.append({
                        "listing_id": listing_id,
                        "price": best_price,
                        "total_cost": total_cost,
                        "listing": listing
                    })
                else:
                    counter_offers.append({
                        "listing_id": listing_id,
                        "price": best_price,
                        "total_cost": total_cost,
                        "listing": listing
                    })
            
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
        print(f"[Negotiation] Accepted deals: {len(accepted_deals)}, Counter offers: {len(counter_offers)}")
        if accepted_deals:
            print(f"[Negotiation] Accepted deals details: {[(d['listing_id'], d['price'], d['total_cost']) for d in accepted_deals]}")
        if counter_offers:
            print(f"[Negotiation] Counter offers details: {[(d['listing_id'], d['price'], d['total_cost']) for d in counter_offers]}")
        
        # Select best deal: prefer accepted deals, then lowest total cost
        best_deal = None
        if accepted_deals:
            # Among accepted deals, pick the one with lowest total cost
            best_deal_data = min(accepted_deals, key=lambda x: x["total_cost"])
            best_deal = {
                "listing_id": best_deal_data["listing_id"],
                "price": best_deal_data["price"],
                "reasoning": f"Selected accepted deal from {best_deal_data['listing'].get('seller_name', 'seller')} at ${best_deal_data['price']:.2f} (total: ${best_deal_data['total_cost']:.2f})"
            }
            print(f"[Negotiation] Selected from accepted deals: listing_id={best_deal['listing_id']}, price=${best_deal['price']:.2f}")
        elif counter_offers:
            # Among counter offers, pick the one with lowest total cost
            best_deal_data = min(counter_offers, key=lambda x: x["total_cost"])
            best_deal = {
                "listing_id": best_deal_data["listing_id"],
                "price": best_deal_data["price"],
                "reasoning": f"Selected best counter-offer from {best_deal_data['listing'].get('seller_name', 'seller')} at ${best_deal_data['price']:.2f} (total: ${best_deal_data['total_cost']:.2f})"
            }
            print(f"[Negotiation] Selected from counter offers: listing_id={best_deal['listing_id']}, price=${best_deal['price']:.2f}")
        else:
            # Fallback: use agent's select_best_deal
            try:
                gradient_agent = get_gradient_agent()
                best_deal = gradient_agent.select_best_deal(listings, final_conversation_history)
            except Exception as e:
                print(f"[Negotiation] Error calling select_best_deal: {e}")
                best_deal = None
        
        print(f"[Negotiation] Best deal selected: {best_deal}")
        
        # Validate best_deal has required fields - ensure we always have a best deal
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
            else:
                # Last resort: use first listing
                if listings:
                    first_listing = listings[0]
                    best_deal = {
                        "listing_id": first_listing.get("id"),
                        "price": first_listing.get("initial_price", 0),
                        "reasoning": f"Selected first available listing as fallback"
                    }
                    print(f"[Negotiation] Using last resort fallback: {best_deal}")
        
        # Update negotiation with best deal
        if negotiation:
            negotiation.status = "completed"
            negotiation.best_deal_listing_id = best_deal.get("listing_id")
            negotiation.best_deal_price = best_deal.get("price")
            negotiation.best_deal_reasoning = best_deal.get("reasoning")
            negotiation.completed_at = datetime.utcnow()
            db.commit()
            print(f"[Negotiation] Negotiation marked as completed in database")
            print(f"[Negotiation] Best deal - listing_id: {negotiation.best_deal_listing_id}, price: ${negotiation.best_deal_price}, reasoning: {negotiation.best_deal_reasoning}")
            
            # Broadcast completion - CRITICAL: This triggers the approval modal
            if _broadcast_update:
                print(f"[Negotiation] Broadcasting completion event with best_deal...")
                try:
                    completion_event = {
                        'type': 'completed',
                        'negotiation_id': negotiation_id,
                        'best_deal': {
                            'listing_id': best_deal.get("listing_id"),
                            'price': float(best_deal.get("price", 0)),
                            'reasoning': best_deal.get("reasoning", "Best deal selected")
                        }
                    }
                    print(f"[Negotiation] Completion event payload: {completion_event}")
                    await _broadcast_update(negotiation_id, completion_event)
                    print(f"[Negotiation] Completion event broadcast sent successfully")
                except Exception as e:
                    print(f"[Negotiation] ERROR broadcasting completion: {str(e)}")
                    import traceback
                    traceback.print_exc()
            else:
                print(f"[Negotiation] WARNING: _broadcast_update is None! Completion event will not be sent.")
        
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
