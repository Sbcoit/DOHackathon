from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from backend.models.database import get_db_engine, get_session_maker, Listing, Negotiation, Message, Conversation
from backend.config import settings
from backend.models.schemas import (
    SearchRequest, SearchResponse, NegotiationCreate, NegotiationResponse,
    NegotiationStartRequest, NegotiationStartResponse, ApprovalRequest, ApprovalResponse
)
from backend.services.negotiation import start_negotiation, set_broadcast_function

# Set up broadcast function for real-time updates
async def broadcast_update(negotiation_id: int, update: dict):
    """Broadcast an update to all connected clients for a negotiation"""
    if negotiation_id in active_connections:
        for queue in active_connections[negotiation_id]:
            try:
                await queue.put(update)
            except Exception:
                pass  # Connection might be closed

set_broadcast_function(broadcast_update)
from backend.services.conversation import get_conversation_by_negotiation
from backend.services.approval import approve_deal
from datetime import datetime
import httpx
import asyncio
import json
from typing import Dict, Set

# Hardcoded seller name mapping to ensure correct names are always shown
SELLER_NAME_MAP = {
    "seller_techdeals": "Sarah Chen",
    "seller_bargainhunter": "Marcus Rodriguez",
    "seller_flexible": "James Thompson"
}

def get_seller_name(listing: Listing) -> str:
    """Get the correct seller name, using mapping if needed"""
    # First try the mapping by seller_id
    if listing.seller_id in SELLER_NAME_MAP:
        return SELLER_NAME_MAP[listing.seller_id]
    # Fallback to stored seller_name
    return listing.seller_name or "Unknown Seller"

router = APIRouter()

# Database dependency
engine = get_db_engine(settings.database_url)
SessionLocal = get_session_maker(engine)

# Store active SSE connections for real-time updates
active_connections: Dict[int, Set[asyncio.Queue]] = {}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/search", response_model=SearchResponse)
async def search_items(request: SearchRequest, db: Session = Depends(get_db)):
    """Search for items (queries mini eBay clone)"""
    
    async with httpx.AsyncClient() as client:
        try:
            # Query mini eBay clone
            response = await client.get(
                "http://localhost:8000/api/mini-ebay/listings/search",
                params={"query": request.query}
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=500, detail="Mini eBay clone error")
            
            data = response.json()
            listings_data = data.get("listings", [])
            
            # Store listings in database
            for listing_data in listings_data:
                existing = db.query(Listing).filter(Listing.id == listing_data["id"]).first()
                if not existing:
                    listing = Listing(
                        id=listing_data["id"],
                        item_name=listing_data["item_name"],
                        seller_id=listing_data["seller_id"],
                        seller_name=listing_data["seller_name"],
                        seller_personality=listing_data["seller_personality"],
                        initial_price=listing_data["initial_price"],
                        condition=listing_data["condition"],
                        shipping_cost=listing_data["shipping_cost"],
                        free_shipping=listing_data["free_shipping"],
                        description=listing_data.get("description"),
                        image_url=listing_data.get("image_url")
                    )
                    db.add(listing)
            
            db.commit()
            
            # Aggregate listings by item_name - show one item per search with lowest price
            from collections import defaultdict
            aggregated = defaultdict(list)
            for listing in listings_data:
                aggregated[listing["item_name"]].append(listing)
            
            # Create aggregated response - one item per search term showing lowest price
            aggregated_listings = []
            for item_name, item_listings in aggregated.items():
                # Find lowest total price (price + shipping)
                best_listing = min(item_listings, key=lambda x: x["initial_price"] + (0 if x["free_shipping"] else x["shipping_cost"]))
                
                # Try to find a listing with an image, otherwise use best listing
                listing_with_image = None
                for listing in item_listings:
                    if listing.get("image_url"):
                        listing_with_image = listing
                        break
                
                # Use listing with image if found, otherwise use best listing
                display_listing = listing_with_image if listing_with_image else best_listing
                
                # Create aggregated listing showing it's available
                aggregated_listings.append({
                    "id": f"aggregated_{best_listing['id']}",
                    "item_name": item_name,
                    "seller_id": "multiple",
                    "seller_name": "Multiple Sellers",
                    "seller_personality": "available",
                    "initial_price": best_listing["initial_price"],
                    "condition": best_listing["condition"],
                    "shipping_cost": best_listing["shipping_cost"],
                    "free_shipping": best_listing["free_shipping"],
                    "description": f"Available from {len(item_listings)} seller(s). Agents will negotiate to find the best deal.",
                    "image_url": display_listing.get("image_url"),  # Use listing with image if available
                    "created_at": best_listing.get("created_at", datetime.utcnow()),  # Use best listing's created_at or current time
                    "all_listing_ids": [l["id"] for l in item_listings]  # Store all IDs for negotiation
                })
            
            return SearchResponse(listings=aggregated_listings)
            
        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Connection error: {str(e)}")


@router.post("/negotiate/start", response_model=NegotiationStartResponse)
async def start_negotiation_endpoint(
    request: NegotiationStartRequest,
    db: Session = Depends(get_db)
):
    """Start negotiation - handles aggregated listings by expanding to all actual listing IDs"""
    
    # Expand aggregated listings to actual listing IDs
    actual_listing_ids = []
    for listing_id in request.listing_ids:
        if listing_id.startswith("aggregated_"):
            # Get the actual listing from database to find all_listing_ids
            base_id = listing_id.replace("aggregated_", "")
            listing = db.query(Listing).filter(Listing.id == base_id).first()
            if listing:
                # Find all listings with same item_name
                all_listings = db.query(Listing).filter(Listing.item_name == listing.item_name).all()
                actual_listing_ids.extend([l.id for l in all_listings])
        else:
            actual_listing_ids.append(listing_id)
    
    # Use actual listing IDs for negotiation
    request.listing_ids = list(set(actual_listing_ids))  # Remove duplicates
    
    # Verify listings exist
    for listing_id in request.listing_ids:
        listing = db.query(Listing).filter(Listing.id == listing_id).first()
        if not listing:
            raise HTTPException(status_code=404, detail=f"Listing {listing_id} not found")
    
    # Create negotiation
    negotiation = Negotiation(
        search_query="",  # Could be passed from request
        status="pending"
    )
    db.add(negotiation)
    db.commit()
    db.refresh(negotiation)
    
    # Start negotiation in background
    asyncio.create_task(start_negotiation(negotiation.id, request.listing_ids))
    
    return NegotiationStartResponse(
        negotiation_id=negotiation.id,
        status=negotiation.status
    )


@router.get("/negotiations/{negotiation_id}", response_model=NegotiationResponse)
async def get_negotiation(
    negotiation_id: int,
    db: Session = Depends(get_db)
):
    """Get negotiation status and conversation"""
    
    negotiation = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    
    if not negotiation:
        raise HTTPException(status_code=404, detail="Negotiation not found")
    
    # Get conversations
    conversations_data = get_conversation_by_negotiation(db, negotiation_id)
    
    # Get all listings from database to map listing_ids to listing info
    all_listings = db.query(Listing).all()
    listing_map = {listing.id: listing for listing in all_listings}
    
    # Convert to response format
    from backend.models.schemas import ConversationResponse, MessageResponse
    
    conversations_resp = []
    for conv_data in conversations_data:
        listing_id = conv_data["listing_id"]
        listing = listing_map.get(listing_id)
        
        messages_resp = [
            MessageResponse(
                id=msg["id"],
                conversation_id=conv_data["id"],
                sender_type=msg["sender_type"],
                content=msg["content"],
                offer_price=msg["offer_price"],
                metadata=msg["metadata"],
                created_at=msg["created_at"]
            )
            for msg in conv_data["messages"]
        ]
        
        conversations_resp.append(
            ConversationResponse(
                id=conv_data["id"],
                negotiation_id=negotiation_id,
                listing_id=listing_id,
                messages=messages_resp,
                created_at=negotiation.created_at
            )
        )
    
    # Also include actual listings in response for frontend to match conversations
    # This helps when frontend only has aggregated listings
    actual_listings_data = []
    for listing in all_listings:
        # Check if this listing is part of any conversation
        if any(conv_data["listing_id"] == listing.id for conv_data in conversations_data):
            # Use the correct seller name from mapping
            correct_seller_name = get_seller_name(listing)
            actual_listings_data.append({
                "id": listing.id,
                "item_name": listing.item_name,
                "seller_name": correct_seller_name,  # Use mapped name
                "seller_id": listing.seller_id,
                "initial_price": listing.initial_price,
                "condition": listing.condition,
                "shipping_cost": listing.shipping_cost,
                "free_shipping": listing.free_shipping,
                "description": listing.description,
                "image_url": listing.image_url,
                "created_at": listing.created_at.isoformat() if listing.created_at else None
            })
    
    return NegotiationResponse(
        id=negotiation.id,
        search_query=negotiation.search_query,
        status=negotiation.status,
        best_deal_listing_id=negotiation.best_deal_listing_id,
        best_deal_price=negotiation.best_deal_price,
        best_deal_reasoning=negotiation.best_deal_reasoning,
        created_at=negotiation.created_at,
        completed_at=negotiation.completed_at,
        conversations=conversations_resp,
        actual_listings=actual_listings_data
    )


@router.get("/negotiations/{negotiation_id}/stream")
async def stream_negotiation_updates(negotiation_id: int):
    """Stream real-time negotiation updates using Server-Sent Events"""
    
    async def event_generator():
        queue = asyncio.Queue()
        
        # Register this connection
        if negotiation_id not in active_connections:
            active_connections[negotiation_id] = set()
        active_connections[negotiation_id].add(queue)
        
        try:
            # Send initial connection message
            yield f"data: {json.dumps({'type': 'connected', 'negotiation_id': negotiation_id})}\n\n"
            
            # Poll for updates and send them
            last_message_ids = set()
            while True:
                try:
                    # Check for updates from queue (non-blocking)
                    try:
                        update = queue.get_nowait()
                        yield f"data: {json.dumps(update)}\n\n"
                    except asyncio.QueueEmpty:
                        pass
                    
                    # Also poll database for new messages
                    db = SessionLocal()
                    try:
                        conversations = db.query(Conversation).filter(
                            Conversation.negotiation_id == negotiation_id
                        ).all()
                        
                        current_message_ids = set()
                        for conv in conversations:
                            messages = db.query(Message).filter(
                                Message.conversation_id == conv.id
                            ).order_by(Message.created_at.desc()).limit(10).all()
                            
                            for msg in messages:
                                current_message_ids.add(msg.id)
                                if msg.id not in last_message_ids:
                                    # New message found
                                    yield f"data: {json.dumps({
                                        'type': 'message',
                                        'message': {
                                            'id': msg.id,
                                            'conversation_id': conv.id,
                                            'listing_id': conv.listing_id,
                                            'sender_type': msg.sender_type,
                                            'content': msg.content,
                                            'offer_price': float(msg.offer_price) if msg.offer_price else None,
                                            'metadata': msg.message_metadata,
                                            'created_at': msg.created_at.isoformat() if msg.created_at else None
                                        }
                                    })}\n\n"
                        
                        last_message_ids = current_message_ids
                        
                        # Check negotiation status
                        negotiation = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
                        if negotiation and negotiation.status == "completed":
                            yield f"data: {json.dumps({
                                'type': 'completed',
                                'negotiation_id': negotiation_id,
                                'best_deal': {
                                    'listing_id': negotiation.best_deal_listing_id,
                                    'price': float(negotiation.best_deal_price) if negotiation.best_deal_price else None,
                                    'reasoning': negotiation.best_deal_reasoning
                                }
                            })}\n\n"
                            break
                    finally:
                        db.close()
                    
                    await asyncio.sleep(0.5)  # Poll every 500ms
                    
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
                    await asyncio.sleep(1)
        finally:
            # Unregister connection
            if negotiation_id in active_connections:
                active_connections[negotiation_id].discard(queue)
                if not active_connections[negotiation_id]:
                    del active_connections[negotiation_id]
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/negotiations/{negotiation_id}/approve", response_model=ApprovalResponse)
async def approve_negotiation(
    negotiation_id: int,
    request: ApprovalRequest,
    db: Session = Depends(get_db)
):
    """Approve or reject a deal"""
    
    result = approve_deal(db, negotiation_id, request.approved)
    
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    
    return ApprovalResponse(
        negotiation_id=negotiation_id,
        action=result["action"],
        created_at=datetime.utcnow()
    )


@router.post("/negotiations/{negotiation_id}/reject")
async def reject_negotiation(
    negotiation_id: int,
    db: Session = Depends(get_db)
):
    """Reject a deal (alias for approve with approved=false)"""
    
    result = approve_deal(db, negotiation_id, False)
    
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    
    return ApprovalResponse(
        negotiation_id=negotiation_id,
        action="rejected",
        created_at=datetime.utcnow()
    )
