from sqlalchemy.orm import Session
from backend.models.database import Negotiation, Approval
from datetime import datetime
from typing import Dict


def approve_deal(
    db: Session,
    negotiation_id: int,
    approved: bool
) -> Dict:
    """Handle user approval/rejection of a deal"""
    
    negotiation = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    
    if not negotiation:
        return {
            "status": "error",
            "message": "Negotiation not found"
        }
    
    if negotiation.status != "completed":
        return {
            "status": "error",
            "message": "Negotiation not completed yet"
        }
    
    # Create approval record
    approval = Approval(
        negotiation_id=negotiation_id,
        action="approved" if approved else "rejected"
    )
    db.add(approval)
    
    # Update negotiation status
    if approved:
        negotiation.status = "approved"
        # Here you could trigger transaction finalization logic
    else:
        negotiation.status = "rejected"
    
    db.commit()
    
    return {
        "status": "success",
        "negotiation_id": negotiation_id,
        "action": "approved" if approved else "rejected"
    }
