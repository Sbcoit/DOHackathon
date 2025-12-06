from sqlalchemy.orm import Session
from backend.models.database import Conversation, Message, Negotiation
from typing import List, Dict


def get_conversation_by_negotiation(
    db: Session,
    negotiation_id: int
) -> List[Dict]:
    """Get all conversations for a negotiation"""
    
    conversations = db.query(Conversation).filter(
        Conversation.negotiation_id == negotiation_id
    ).all()
    
    result = []
    for conv in conversations:
        messages = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).order_by(Message.created_at).all()
        
        result.append({
            "id": conv.id,
            "listing_id": conv.listing_id,
            "messages": [
                {
                    "id": msg.id,
                    "sender_type": msg.sender_type,
                    "content": msg.content,
                    "offer_price": msg.offer_price,
                    "metadata": msg.message_metadata,
                    "created_at": msg.created_at.isoformat()
                }
                for msg in messages
            ]
        })
    
    return result
