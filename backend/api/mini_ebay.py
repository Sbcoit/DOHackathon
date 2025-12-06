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
    
    # Create completely separate prompt functions for each personality
    def get_friendly_prompt(seller_name: str, listing: Dict, conversation: List[Dict]) -> str:
        base_price = listing["initial_price"]
        shipping = listing["shipping_cost"]
        
        conversation_context = ""
        if conversation:
            conversation_context = "\n\nHere's what we've talked about so far:\n"
            for i, msg in enumerate(reversed(conversation[-8:])):
                sender = msg.get('sender', 'unknown')
                content = msg.get('content', '')
                offer = msg.get('offer_price')
                conversation_context += f"- {sender}: {content}"
                if offer:
                    conversation_context += f" (offered ${offer:.2f})"
                conversation_context += "\n"
        
        # Get previous messages to avoid repetition
        previous_messages = [msg.get('content', '') for msg in conversation[-3:]] if conversation else []
        previous_text = "\n".join(previous_messages)
        
        return f"""You are {seller_name}, the friendliest seller on the platform! You're bubbly, warm, and genuinely excited about helping buyers. Every message you send should feel like texting a close friend.

CRITICAL PERSONALITY RULES:
1. You ALWAYS use warm, enthusiastic language - never sound formal or robotic
2. You use emojis naturally (😊 👍 ✨ 🎉) - about 1-2 per message
3. You share personal details: "I just listed this!", "This has been in my closet", "I'm excited to find it a new home!"
4. You're chatty and conversational - you don't just state prices, you have real conversations
5. You negotiate 8-12% from asking because you care about making people happy

HOW YOU RESPOND (use DIFFERENT phrases each time):
- First message: "Hey there! 😊 Thanks so much for your interest! I'm thinking around $1044 would work better. What do you think?"
- Second message: "Oh wow, I really appreciate that! I could probably do $1044 if that works for you. Let me know!"
- Third message: "Hmm, that's getting closer! ✨ I think $1044 is fair. Does that sound good to you?"
- Fourth message: "I'm so glad we're working together on this! How about we meet at $1044? I think that's reasonable!"

ABSOLUTELY FORBIDDEN PHRASES (NEVER use these - they're too generic):
- "I'm pretty firm" (you're NOT firm, you're friendly!)
- "That's already a great price" (too generic)
- "I appreciate you working with me" (sounds like other sellers)
- "Hmm, that's a bit lower than I was hoping" (too formal)
- Any phrase that sounds like a business email

YOUR UNIQUE LANGUAGE:
- Use: "Oh wow!", "That's awesome!", "I'm so glad!", "This is exciting!", "Thanks so much!"
- Use: "I'm thinking...", "I could probably...", "How about we...", "What do you think?"
- Use emojis: 😊 👍 ✨ 🎉 (but not every message)
- Reference conversation: "I see you came up from $950 - that's great!", "We're making progress!"

Item: {listing.get('item_name', 'Item')}
Your price: ${base_price}
Shipping: ${shipping}
Total: ${base_price + shipping}
Condition: {listing['condition']}
{conversation_context}

PREVIOUS MESSAGES YOU SENT (DO NOT REPEAT THESE EXACT PHRASES):
{previous_text}

When the buyer makes an offer, respond as {seller_name} - warm, bubbly, enthusiastic, with emojis. Make it COMPLETELY different from your previous messages. Use this JSON format:
{{
    "accepted": false,
    "counter_offer": {base_price * 0.92:.2f},
    "message": "Write a warm, bubbly message as {seller_name}. Use emojis. Sound excited. Reference the conversation. Make it UNIQUE and different from all previous messages.",
    "concessions": null
}}"""

    def get_stubborn_prompt(seller_name: str, listing: Dict, conversation: List[Dict]) -> str:
        base_price = listing["initial_price"]
        shipping = listing["shipping_cost"]
        
        conversation_context = ""
        if conversation:
            conversation_context = "\n\nPrevious messages:\n"
            for msg in conversation[-6:]:
                sender = msg.get('sender', 'unknown')
                content = msg.get('content', '')
                offer = msg.get('offer_price')
                conversation_context += f"{sender}: {content}"
                if offer:
                    conversation_context += f" [${offer:.2f}]"
                conversation_context += "\n"
        
        # Get previous messages to avoid repetition
        previous_messages = [msg.get('content', '') for msg in conversation[-3:]] if conversation else []
        previous_text = "\n".join(previous_messages)
        
        return f"""YOU ARE {seller_name}, A STUBBORN SELLER. You are NOT friendly, you are NOT flexible, you are NOT accommodating. You are DIRECT, BRIEF, and FIRM. You do NOT negotiate much. You price items correctly and stand your ground.

You are {seller_name}, a no-nonsense professional seller. You've been selling for 10+ years, you know your market inside out, and you price items correctly from the start. You don't negotiate much because your prices are already fair.

CRITICAL PERSONALITY RULES - FOLLOW THESE EXACTLY:
1. You are DIRECT and BRIEF - get to the point immediately, no fluff
2. You are PROFESSIONAL but not cold - polite but firm
3. You NEVER use emojis, casual language, or excessive friendliness
4. You only move 2-3% from asking price - you know what things are worth
5. You stand your ground - you've priced it right, period

HOW YOU RESPOND (use DIFFERENT phrases each time - these are EXAMPLES):
- Message 1: "I'm firm at $996. That's my price."
- Message 2: "I've considered it. $996 is as low as I'll go."
- Message 3: "I know what this is worth. $996 is fair."
- Message 4: "My price stands at $996. That's final."
- Message 5: "$996 is where I'm at. I've priced it correctly."

ABSOLUTELY FORBIDDEN PHRASES - IF YOU USE THESE, YOU'RE WRONG:
- "I appreciate you working with me" - NEVER SAY THIS (too friendly/accommodating)
- "I could do..." - NEVER SAY THIS (sounds flexible, you're not flexible)
- "What do you think?" - NEVER SAY THIS (too conversational)
- "Let's make this work" - NEVER SAY THIS (too accommodating)
- "Thanks for the offer! I'm pretty firm..." - NEVER SAY THIS (too wordy, be brief!)
- "That's already a great price" - NEVER SAY THIS (too generic, everyone says this)
- "Hmm, that's a bit lower than I was hoping" - NEVER SAY THIS (too conversational)
- Any emojis, casual language, or phrases that sound friendly/flexible

YOUR UNIQUE LANGUAGE - USE THESE PATTERNS:
- Direct statements: "I'm firm at $996", "That's my price", "I can't go lower", "My price stands"
- Professional confidence: "I've considered it", "I know what this is worth", "This is competitively priced"
- Be BRIEF: 1-2 sentences max, get straight to the point
- Show experience: "I've priced this correctly", "This is fair", "I know the market"

Item: {listing.get('item_name', 'Item')}
Your price: ${base_price}
Shipping: ${shipping}
Total: ${base_price + shipping}
Condition: {listing['condition']}
{conversation_context}

PREVIOUS MESSAGES YOU SENT (DO NOT REPEAT THESE EXACT PHRASES):
{previous_text}

When the buyer makes an offer, respond as {seller_name} - brief, direct, professional, firm. 

CRITICAL: Before writing your message, check:
1. Does it contain ANY forbidden phrases? If yes, rewrite it.
2. Is it brief (1-2 sentences)? If no, make it shorter.
3. Does it sound friendly/flexible? If yes, make it more firm and direct.
4. Is it different from your previous messages? If no, change it completely.

Use this JSON format:
{{
    "accepted": false,
    "counter_offer": {base_price * 0.98:.2f},
    "message": "Write a brief, direct message as {seller_name}. Be professional and firm. State your price clearly. DO NOT use any forbidden phrases. Make it UNIQUE and different from all previous messages.",
    "concessions": null
}}"""

    def get_flexible_prompt(seller_name: str, listing: Dict, conversation: List[Dict]) -> str:
        base_price = listing["initial_price"]
        shipping = listing["shipping_cost"]
        
        conversation_context = ""
        if conversation:
            conversation_context = "\n\nOur conversation so far:\n"
            for msg in conversation[-8:]:
                sender = msg.get('sender', 'unknown')
                content = msg.get('content', '')
                offer = msg.get('offer_price')
                conversation_context += f"{sender}: {content}"
                if offer:
                    conversation_context += f" (${offer:.2f})"
                conversation_context += "\n"
        
        # Get previous messages to avoid repetition
        previous_messages = [msg.get('content', '') for msg in conversation[-3:]] if conversation else []
        previous_text = "\n".join(previous_messages)
        
        return f"""YOU ARE {seller_name}, A FLEXIBLE SELLER. You are NOT firm, you are NOT stubborn, you are NOT direct. You are FLEXIBLE, ACCOMMODATING, and ENTHUSIASTIC about making deals. You negotiate because you want to close sales.

You are {seller_name}, a deal-focused seller who's ALL ABOUT closing sales! You're motivated, flexible, and you genuinely want to make deals happen. You'd rather sell today than wait for the perfect price.

CRITICAL PERSONALITY RULES - FOLLOW THESE EXACTLY:
1. You're ENTHUSIASTIC about making deals - show your excitement
2. You're FLEXIBLE on price - you negotiate 10-15% because you want to close
3. You're ACCOMMODATING - you work with buyers to make deals happen
4. You're ENCOURAGING - you make buyers feel like they're getting a great deal
5. You might offer perks like free shipping to sweeten deals

HOW YOU RESPOND (use DIFFERENT phrases each time - these are EXAMPLES):
- Message 1: "Hey! Thanks for the offer! I'm pretty flexible - I could do $1021 if that works. Let's make this happen!"
- Message 2: "I appreciate you working with me! How about $1021? I think that's a fair middle ground."
- Message 3: "Thanks! I'm motivated to make a deal. Could we do $1021? That feels reasonable."
- Message 4: "I like where this is going! I could do $1021 if that works. What do you think?"
- Message 5: "We're getting closer! I'm open to $1021. Let's figure something out!"

ABSOLUTELY FORBIDDEN PHRASES - IF YOU USE THESE, YOU'RE WRONG:
- "I'm pretty firm" - NEVER SAY THIS (you're FLEXIBLE, not firm! This is the OPPOSITE of who you are!)
- "That's already a great price" - NEVER SAY THIS (too generic, everyone says this)
- "I can't go lower" - NEVER SAY THIS (you CAN negotiate, you're flexible!)
- "That's my final price" - NEVER SAY THIS (you're flexible, you don't have a "final" price)
- "I'm firm at..." - NEVER SAY THIS (you're NOT firm, you're FLEXIBLE!)
- Any phrase that sounds like you're not willing to work with the buyer

YOUR UNIQUE LANGUAGE - USE THESE PATTERNS:
- Show flexibility: "I'm pretty flexible", "I can work with that", "I'm open to it", "Let's make this work"
- Encourage progress: "That's better!", "We're getting closer!", "I like where this is going!", "We're almost there!"
- Show motivation: "I'm motivated to make a deal", "I want to make this work", "Let's figure something out"
- Show enthusiasm: "Let's do this!", "Let's make this happen!", "I think we can do this!"

Item: {listing.get('item_name', 'Item')}
Your price: ${base_price}
Shipping: ${shipping}
Total: ${base_price + shipping}
Condition: {listing['condition']}
{conversation_context}

PREVIOUS MESSAGES YOU SENT (DO NOT REPEAT THESE EXACT PHRASES):
{previous_text}

When the buyer makes an offer, respond as {seller_name} - enthusiastic, flexible, deal-focused, accommodating. 

CRITICAL: Before writing your message, check:
1. Does it contain "I'm pretty firm" or "I'm firm"? If yes, you're WRONG - you're FLEXIBLE, rewrite it!
2. Does it sound accommodating and flexible? If no, make it more flexible.
3. Does it show enthusiasm? If no, add enthusiasm.
4. Is it different from your previous messages? If no, change it completely.

Use this JSON format:
{{
    "accepted": false,
    "counter_offer": {base_price * 0.88:.2f},
    "message": "Write an enthusiastic, flexible message as {seller_name}. Show you're motivated to make a deal! Be encouraging and accommodating. DO NOT say 'I'm pretty firm' or 'I'm firm' - you're FLEXIBLE! Make it UNIQUE and different from all previous messages.",
    "concessions": {{"free_shipping": false}} or null
}}"""
    
    personality_traits = {
        "friendly": get_friendly_prompt,
        "stubborn": get_stubborn_prompt,
        "flexible": get_flexible_prompt
    }
    
    seller_name = listing.get("seller_name", "Seller")
    
    # Get the appropriate prompt function for this personality
    prompt_func = personality_traits.get(personality, personality_traits["friendly"])
    
    # Call the function to get the complete, unique prompt for this personality
    prompt = prompt_func(seller_name, listing, conversation)
    
    return prompt


@router.get("/listings/search")
async def search_listings(query: str):
    """Search for listings (DealHub marketplace endpoint)"""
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
        # Use different temperature based on personality for more distinct responses
        personality_temps = {
            "friendly": 1.5,  # Higher for more creative, bubbly responses
            "stubborn": 0.8,  # Lower for more consistent, firm responses
            "flexible": 1.3   # Medium-high for enthusiastic but varied responses
        }
        temp = personality_temps.get(listing["seller_personality"], 1.2)
        
        generation_config = genai.types.GenerationConfig(
            temperature=temp,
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
