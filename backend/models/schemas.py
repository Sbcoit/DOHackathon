from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


# Listing schemas
class ListingBase(BaseModel):
    item_name: str
    seller_id: str
    seller_name: str
    seller_personality: str
    initial_price: float
    condition: str
    shipping_cost: float = 0.0
    free_shipping: bool = False
    description: Optional[str] = None
    image_url: Optional[str] = None


class ListingCreate(ListingBase):
    id: str


class ListingResponse(ListingBase):
    id: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# Message schemas
class MessageCreate(BaseModel):
    conversation_id: int
    sender_type: str  # "agent", "seller", "system"
    content: str
    offer_price: Optional[float] = None
    metadata: Optional[dict] = None


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender_type: str
    content: str
    offer_price: Optional[float] = None
    metadata: Optional[dict] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# Conversation schemas
class ConversationResponse(BaseModel):
    id: int
    negotiation_id: int
    listing_id: str
    created_at: datetime
    messages: List[MessageResponse] = []
    
    class Config:
        from_attributes = True


# Negotiation schemas
class NegotiationCreate(BaseModel):
    search_query: str


class NegotiationResponse(BaseModel):
    id: int
    search_query: str
    status: str
    best_deal_listing_id: Optional[str] = None
    best_deal_price: Optional[float] = None
    best_deal_reasoning: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    conversations: List[ConversationResponse] = []
    actual_listings: Optional[List[Dict]] = None  # Include actual listings for conversation matching
    
    class Config:
        from_attributes = True


# Search schemas
class SearchRequest(BaseModel):
    query: str


class SearchResponse(BaseModel):
    listings: List[ListingResponse]


# Negotiation start schemas
class NegotiationStartRequest(BaseModel):
    listing_ids: List[str]


class NegotiationStartResponse(BaseModel):
    negotiation_id: int
    status: str


# Agent action schemas
class AgentAction(BaseModel):
    """Structured JSON output from Gradient AI agent"""
    action: str = Field(..., description="Action to take: sendOffer, counterOffer, accept, reject, selectBestDeal")
    seller_id: Optional[str] = None
    listing_id: Optional[str] = None
    offer_price: Optional[float] = None
    reasoning: str = Field(..., description="Reasoning behind this action")
    metadata: Optional[dict] = None


# Seller response schemas
class SellerOfferResponse(BaseModel):
    accepted: bool
    counter_offer: Optional[float] = None
    message: str
    concessions: Optional[dict] = None  # e.g., {"free_shipping": True}


# Approval schemas
class ApprovalRequest(BaseModel):
    approved: bool


class ApprovalResponse(BaseModel):
    negotiation_id: int
    action: str
    created_at: datetime
