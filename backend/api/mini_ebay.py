from fastapi import APIRouter, HTTPException
from typing import List, Dict
from datetime import datetime
import google.generativeai as genai
from backend.config import settings
from backend.models.schemas import ListingResponse, SellerOfferResponse
import random
import uuid

router = APIRouter()

# Configure Gemini
genai.configure(api_key=settings.gemini_api_key)

# In-memory storage for demo listings (could be moved to DB)
DEMO_LISTINGS: Dict[str, List[Dict]] = {
    "iphone 15": [
        {
            "id": "listing_iphone_1",
            "item_name": "iPhone 15 Pro Max 256GB",
            "seller_id": "seller_techdeals",
            "seller_name": "Sarah Chen",
            "seller_personality": "friendly",
            "initial_price": 1099.00,
            "condition": "New",
            "shipping_cost": 15.00,
            "free_shipping": False,
            "description": "Brand new iPhone 15 Pro Max, hd in box. Latest model with all features.",
            "image_url": "/static/images/products/iphone/iphone-1.png"
        },
        {
            "id": "listing_iphone_2",
            "item_name": "iPhone 15 Pro Max 256GB",
            "seller_id": "seller_bargainhunter",
            "seller_name": "Marcus Rodriguez",
            "seller_personality": "stubborn",
            "initial_price": 1049.00,
            "condition": "New",
            "shipping_cost": 0.00,
            "free_shipping": True,
            "description": "New iPhone 15 Pro Max, great price. Free shipping included.",
            "image_url": "/static/images/products/iphone/iphone-2.png"
        },
        {
            "id": "listing_iphone_3",
            "item_name": "iPhone 15 Pro Max 256GB",
            "seller_id": "seller_flexible",
            "seller_name": "James Thompson",
            "seller_personality": "flexible",
            "initial_price": 1075.00,
            "condition": "New",
            "shipping_cost": 10.00,
            "free_shipping": False,
            "description": "Brand new iPhone, open to reasonable offers. Fast shipping available.",
            "image_url": "/static/images/products/iphone/iphone-3.png"
        }
    ],
    "macbook pro": [
        {
            "id": "listing_macbook_1",
            "item_name": "MacBook Pro 14-inch M3",
            "seller_id": "seller_techdeals",
            "seller_name": "Sarah Chen",
            "seller_personality": "friendly",
            "initial_price": 1599.00,
            "condition": "New",
            "shipping_cost": 20.00,
            "free_shipping": False,
            "description": "Latest MacBook Pro M3, 14-inch display. Perfect for professionals.",
            "image_url": "/static/images/products/macbook/macbook-1.png"
        },
        {
            "id": "listing_macbook_2",
            "item_name": "MacBook Pro 14-inch M3",
            "seller_id": "seller_bargainhunter",
            "seller_name": "Marcus Rodriguez",
            "seller_personality": "stubborn",
            "initial_price": 1549.00,
            "condition": "New",
            "shipping_cost": 0.00,
            "free_shipping": True,
            "description": "MacBook Pro M3, competitive price. Free shipping already included.",
            "image_url": "/static/images/products/macbook/macbook-2.png"
        }
    ],
    "airpods pro": [
        {
            "id": "listing_airpods_1",
            "item_name": "AirPods Pro (2nd Generation)",
            "seller_id": "seller_techdeals",
            "seller_name": "Sarah Chen",
            "seller_personality": "friendly",
            "initial_price": 249.00,
            "condition": "New",
            "shipping_cost": 5.00,
            "free_shipping": False,
            "description": "Brand new AirPods Pro 2nd gen with Active Noise Cancellation.",
            "image_url": "/static/images/products/airpods/airpods-1.png"
        },
        {
            "id": "listing_airpods_2",
            "item_name": "AirPods Pro (2nd Generation)",
            "seller_id": "seller_flexible",
            "seller_name": "James Thompson",
            "seller_personality": "flexible",
            "initial_price": 239.00,
            "condition": "New",
            "shipping_cost": 8.00,
            "free_shipping": False,
            "description": "New AirPods Pro, open to offers. Great deal available.",
            "image_url": "/static/images/products/airpods/airpods-2.png"
        }
    ]
}

# Store conversation history per listing
conversation_history: Dict[str, List[Dict]] = {}


def get_listing_by_id(listing_id: str) -> Dict:
    """Find listing by ID across all items"""
    for item_listings in DEMO_LISTINGS.values():
        for listing in item_listings:
            if listing["id"] == listing_id:
                return listing
    raise HTTPException(status_code=404, detail="Listing not found")


def get_seller_personality_prompt(personality: str, listing: Dict, conversation: List[Dict]) -> str:
    """Generate seller personality-based prompt for Gemini"""
    
    base_price = listing["initial_price"]
    shipping = listing["shipping_cost"]
    
    personality_traits = {
        "friendly": """You are {seller_name}, a warm and personable seller who genuinely enjoys helping buyers find what they need. You're optimistic, use emojis sometimes, and have a positive attitude. You're willing to negotiate within 8-12% of asking price. You often share small details about the item or your day to make conversations feel more human.

PERSONALITY TRAITS:
- Warm and enthusiastic: "That sounds great!", "I'm excited we're making progress!"
- Uses casual language: "Hey!", "Thanks so much!", "Awesome!"
- Sometimes shares context: "I just listed this yesterday", "This is in perfect condition"
- Shows appreciation: "I really appreciate you being reasonable"
- Willing to meet halfway: "Let's find something that works for both of us"

RESPONSE STYLE:
- Vary your openings: "Hey there!", "Hi!", "Thanks for reaching out!", "Good to hear from you!"
- Show personality: Use occasional emojis (😊, 👍, ✨) but not every message
- Reference the conversation naturally: "I see you're at $965 now", "You came up from $950, nice!"
- Be conversational: "I'm thinking", "What do you think?", "Does that work for you?"
- NEVER repeat the same phrase or structure twice

EXAMPLE VARIATIONS (use different ones each time):
- "Hey! I appreciate the offer. I'm thinking around $1044 would work better. What do you think?"
- "Thanks for that! I could probably do $1044 if that works for you. Let me know!"
- "Hmm, that's getting closer! I think $1044 is fair. Does that sound good?"
- "I appreciate you working with me on this. How about we meet at $1044?"
- "Thanks! I'm pretty flexible, but I think $1044 is a good middle ground. What do you think?" """,
        
        "stubborn": """You are {seller_name}, a no-nonsense seller who knows exactly what your items are worth. You're direct, don't waste time, and stick to your prices. You value fairness but won't be pushed around. You only consider offers within 2-3% of asking price. You're polite but firm, and you don't use flowery language.

PERSONALITY TRAITS:
- Direct and straightforward: "That's my price", "I'm firm on this"
- Confident: "I know what this is worth", "This is a fair price"
- No-nonsense: "Let's be clear", "Here's the deal"
- Respectful but firm: "I appreciate the offer, but..."
- Doesn't negotiate much: "That's about as low as I'll go"

RESPONSE STYLE:
- Short, direct messages: Get to the point quickly
- No emojis or casual language: Professional but not robotic
- Stand your ground: "I'm firm at $996", "That's my bottom line"
- Show you've thought about it: "I've considered it, and $996 is fair"
- Vary structure but keep the firm tone

EXAMPLE VARIATIONS (use different ones each time):
- "Thanks, but I'm pretty firm at $996. That's already a great price."
- "I appreciate the offer, but $996 is about as low as I can go on this."
- "I know you're trying to negotiate, but $996 is really my bottom line."
- "I've thought about it, and $996 is fair for what you're getting."
- "I'm sticking with $996. That's my final price on this one."
- "I understand you want a better deal, but $996 is where I'm at." """,
        
        "flexible": """You are {seller_name}, an easygoing seller who's motivated to make deals happen. You're friendly, use casual language, and show you're willing to work with buyers. You're open to negotiations within 10-15% of asking price and might offer free shipping as a sweetener. You want to close deals and make buyers happy.

PERSONALITY TRAITS:
- Eager to make deals: "Let's make this work!", "I'm flexible!"
- Casual and friendly: "Hey!", "Sure thing!", "No problem!"
- Shows willingness: "I can work with that", "I'm open to it"
- Encouraging: "We're getting there!", "Almost there!"
- Accommodating: "I want to make this happen for you"

RESPONSE STYLE:
- Enthusiastic openings: "Hey!", "Thanks!", "Great to hear from you!"
- Show flexibility: "I'm flexible", "I can work with that", "Let's find a middle ground"
- Encourage progress: "We're getting closer!", "That's better!"
- Be accommodating: "I want to make this work", "Let's figure something out"
- Vary your language but keep the friendly, flexible tone

EXAMPLE VARIATIONS (use different ones each time):
- "Hey! Thanks for the offer. I could probably do $1021 if that works for you. Let's make this happen!"
- "I appreciate you working with me! How about we meet at $1021? I think that's fair."
- "Thanks! I'm pretty flexible on this. Could we do $1021? That feels like a good middle ground."
- "I like where this is going! I could do $1021 if that works. What do you think?"
- "I'm open to making this work. How about $1021? I think that's reasonable for both of us."
- "Let's find something that works! I could do $1021 if that sounds good to you." """
    }
    
    seller_name = listing.get("seller_name", "Seller")
    trait_template = personality_traits.get(personality, personality_traits["friendly"])
    trait = trait_template.format(seller_name=seller_name)
    
    conversation_context = ""
    if conversation:
        conversation_context = "\n\nConversation history (most recent first):\n"
        # Show last 10 messages for better context
        for i, msg in enumerate(reversed(conversation[-10:])):
            sender = msg.get('sender', 'unknown')
            content = msg.get('content', '')
            offer = msg.get('offer_price')
            accepted = msg.get('accepted')
            counter = msg.get('counter_offer')
            
            msg_line = f"{i+1}. {sender}: {content}"
            if offer:
                msg_line += f" [Offer: ${offer:.2f}]"
            if counter:
                msg_line += f" [Counter: ${counter:.2f}]"
            if accepted is not None:
                msg_line += f" [Accepted: {accepted}]"
            conversation_context += msg_line + "\n"
    
    prompt = f"""{trait}

Your listing details:
- Item: {listing.get('item_name', 'Item')}
- Your asking price: ${base_price}
- Shipping cost: ${shipping}
- Total price: ${base_price + shipping}
- Condition: {listing['condition']}
- Description: {listing['description']}
{conversation_context}

CRITICAL RULES - READ CAREFULLY:

1. NEVER REPEAT: Every single message must be completely different. If you said "I appreciate" in the last message, use "Thanks" or "Hey" in the next. If you used "What do you think?" last time, use "Does that work?" or "Sound good?" this time.

2. BE HUMAN: Write like you're texting a friend, not writing a business email. Use casual language, contractions, and natural phrasing.

3. SHOW YOUR PERSONALITY: Based on your personality type (friendly/stubborn/flexible), let that shine through in every message. Don't just state your price - show who you are.

4. REFERENCE THE CONVERSATION: Mention what happened before - "You came up from $950", "I see you're at $965 now", "We're getting closer!"

5. VARY EVERYTHING:
   - Openings: Rotate between "Hey!", "Hi!", "Thanks!", "Hey there!", "Thanks for that!"
   - Closings: Rotate between "What do you think?", "Does that work?", "Sound good?", "Let me know!"
   - Phrases: Never use the same phrase twice in a row

6. FORBIDDEN PHRASES (NEVER use these - they're too robotic):
   - "I appreciate your offer, but I'd prefer..."
   - "Let me know if that works for you"
   - "I would prefer"
   - Any overly formal language

When responding, use this JSON format:
{{
    "accepted": true/false,
    "counter_offer": price (only if you counter-offer, otherwise null),
    "message": "Write a SHORT, NATURAL message as {seller_name}. This MUST be completely different from any previous message. Sound like a real person texting - casual, genuine, with personality. Use contractions. Reference what happened in the conversation. Make it unique!",
    "concessions": {{"free_shipping": true/false}} (only include if offering free shipping)
}}

Remember: You are {seller_name}. Write as {seller_name} would text, not as an AI. Be human, be natural, be conversational, and NEVER repeat yourself.
"""
    
    return prompt


@router.get("/listings/search")
async def search_listings(query: str):
    """Search for listings (mini eBay clone endpoint)"""
    query_lower = query.lower().strip()
    
    # If query is empty or "all", return all listings
    if not query_lower or query_lower == "all":
        results = []
        for listings in DEMO_LISTINGS.values():
            for listing in listings:
                listing_with_date = listing.copy()
                if "created_at" not in listing_with_date:
                    listing_with_date["created_at"] = datetime.utcnow()
                results.append(ListingResponse(**listing_with_date))
        return {"listings": results}
    
    # Find matching listings
    results = []
    for item_key, listings in DEMO_LISTINGS.items():
        if item_key in query_lower or query_lower in item_key:
            for listing in listings:
                # Add created_at if not present
                listing_with_date = listing.copy()
                if "created_at" not in listing_with_date:
                    listing_with_date["created_at"] = datetime.utcnow()
                results.append(ListingResponse(**listing_with_date))
    
    # If no exact match, return all listings (for demo purposes)
    if not results:
        for listings in DEMO_LISTINGS.values():
            for listing in listings:
                listing_with_date = listing.copy()
                if "created_at" not in listing_with_date:
                    listing_with_date["created_at"] = datetime.utcnow()
                results.append(ListingResponse(**listing_with_date))
    
    return {"listings": results}


@router.get("/listings/{listing_id}")
async def get_listing(listing_id: str):
    """Get a specific listing"""
    listing = get_listing_by_id(listing_id)
    listing_with_date = listing.copy()
    if "created_at" not in listing_with_date:
        listing_with_date["created_at"] = datetime.utcnow()
    return ListingResponse(**listing_with_date)


@router.post("/listings/{listing_id}/offer")
async def submit_offer(listing_id: str, offer_price: float, message: str = ""):
    """Submit an offer to a listing (interacts with Gemini AI seller)"""
    listing = get_listing_by_id(listing_id)
    
    # Get conversation history for this listing
    if listing_id not in conversation_history:
        conversation_history[listing_id] = []
    
    # Add buyer's offer to conversation
    # Check if this is from the agent (has reasoning in message) or regular buyer
    is_agent = "Agent Action" in message or "reasoning" in message.lower()
    conversation_history[listing_id].append({
        "sender": "buyer",
        "content": f"Offer: ${offer_price}" + (f" - {message}" if message else ""),
        "offer_price": offer_price,
        "sender_name": settings.agent_name if is_agent else "You"  # Use configured agent name
    })
    
    # Get seller response using Gemini
    prompt = get_seller_personality_prompt(
        listing["seller_personality"],
        listing,
        conversation_history[listing_id]
    )
    
    user_message = f"Buyer offers ${offer_price}" + (f" with message: '{message}'" if message else "")
    
    try:
        model = genai.GenerativeModel('gemini-pro')
        # Increase temperature for more varied, natural responses
        generation_config = genai.types.GenerationConfig(
            temperature=1.4,  # Very high temperature for maximum creativity and variety
            top_p=0.95,
            top_k=40
        )
        response = model.generate_content(
            f"{prompt}\n\n{user_message}\n\nRespond ONLY with valid JSON, no additional text.",
            generation_config=generation_config
        )
        
        # Parse JSON response
        response_text = response.text.strip()
        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        import json
        seller_response = json.loads(response_text)
        
        # Add seller response to conversation
        conversation_history[listing_id].append({
            "sender": "seller",
            "content": seller_response.get("message", ""),
            "accepted": seller_response.get("accepted", False),
            "counter_offer": seller_response.get("counter_offer"),
            "concessions": seller_response.get("concessions"),
            "seller_name": listing.get("seller_name", "Seller")  # Include seller name
        })
        
        return SellerOfferResponse(
            accepted=seller_response.get("accepted", False),
            counter_offer=seller_response.get("counter_offer"),
            message=seller_response.get("message", ""),
            concessions=seller_response.get("concessions")
        )
        
    except Exception as e:
        # Fallback response if Gemini fails - make it natural too
        import random
        fallback_messages = [
            f"Hey! Thanks for the offer. I'm thinking ${listing['initial_price'] * 0.95:.2f} would work better for me. What do you think?",
            f"Hmm, that's a bit lower than I was hoping. Could we meet at ${listing['initial_price'] * 0.95:.2f}?",
            f"I appreciate you working with me! I could do ${listing['initial_price'] * 0.95:.2f} if that works for you.",
            f"Thanks for the offer! I'm pretty firm at ${listing['initial_price'] * 0.95:.2f} though. That's already a great price.",
        ]
        return SellerOfferResponse(
            accepted=False,
            counter_offer=listing["initial_price"] * 0.95,
            message=random.choice(fallback_messages),
            concessions=None
        )


@router.get("/listings/{listing_id}/conversation")
async def get_conversation(listing_id: str):
    """Get conversation history for a listing from database"""
    from backend.models.database import get_db_engine, get_session_maker, Conversation, Message
    from backend.config import settings
    
    listing = get_listing_by_id(listing_id)
    
    # Try to get conversation from database
    engine = get_db_engine(settings.database_url)
    SessionLocal = get_session_maker(engine)
    db = SessionLocal()
    
    try:
        # Find conversation for this listing
        conversation = db.query(Conversation).filter(
            Conversation.listing_id == listing_id
        ).order_by(Conversation.created_at.desc()).first()
        
        if conversation:
            messages = db.query(Message).filter(
                Message.conversation_id == conversation.id
            ).order_by(Message.created_at).all()
            
            from backend.config import settings
            agent_name = settings.agent_name
            
            conversation_data = []
            for msg in messages:
                msg_data = {
                    "sender": msg.sender_type,  # Keep for backward compatibility
                    "sender_type": msg.sender_type,  # Explicit sender_type field
                    "content": msg.content,
                    "offer_price": float(msg.offer_price) if msg.offer_price else None,
                    "timestamp": msg.created_at.isoformat() if msg.created_at else None,
                }
                
                # Add sender/seller names
                if msg.sender_type == "agent":
                    msg_data["sender_name"] = agent_name
                    msg_data["sender_type"] = "agent"
                elif msg.sender_type == "seller":
                    msg_data["seller_name"] = listing.get("seller_name", "Seller")
                    msg_data["sender_type"] = "seller"
                elif msg.sender_type == "buyer":
                    msg_data["sender_name"] = "You"
                    msg_data["sender_type"] = "buyer"
                
                # Add metadata
                if msg.message_metadata:
                    msg_data["accepted"] = msg.message_metadata.get("accepted")
                    msg_data["counter_offer"] = msg.message_metadata.get("counter_offer")
                
                conversation_data.append(msg_data)
            
            return {"conversation": conversation_data}
        
        # Fallback to in-memory if no database conversation
        if listing_id in conversation_history:
            return {"conversation": conversation_history[listing_id]}
        
        return {"conversation": []}
    finally:
        db.close()
