"""SS-10 Rate and review a tailor."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Order, Review, User
from ..schemas import ReviewIn
from ..security import require_role
from .tailors import rating_of

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.post("", status_code=201)
def add_review(data: ReviewIn, user: User = Depends(require_role("customer")), db: Session = Depends(get_db)):
    o = db.get(Order, data.order_id)
    if o is None or o.customer_id != user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    if o.status != "Delivered":
        raise HTTPException(status_code=400, detail="You can review only delivered orders")
    if db.query(Review).filter(Review.order_id == o.id).first():
        raise HTTPException(status_code=409, detail="This order is already reviewed")
    db.add(Review(order_id=o.id, customer_id=user.id, tailor_id=o.tailor_id, rating=data.rating,
                  comment=data.comment.strip()))
    db.commit()
    avg, count = rating_of(db, o.tailor_id)
    return {"tailor_rating": avg, "review_count": count}
