"""SS-6 Place order, SS-7 Accept/reject and update status, SS-8 Track order."""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import GarmentPrice, Order, OrderStatusHistory, TailorProfile, User
from ..schemas import OrderIn, StatusIn
from ..security import current_user, require_role

router = APIRouter(prefix="/api/orders", tags=["orders"])

STAGES = ["Accepted", "Cutting", "Stitching", "Ready", "Delivered"]


def order_out(o: Order, db: Session) -> dict:
    tailor = db.get(TailorProfile, o.tailor_id)
    customer = db.get(User, o.customer_id)
    return {"id": o.id, "garment_type": o.garment_type, "price": o.price, "status": o.status,
            "reject_reason": o.reject_reason, "measurements": json.loads(o.measurements or "{}"),
            "tailor": {"id": tailor.id, "name": tailor.user.name, "user_id": tailor.user_id},
            "customer": {"id": customer.id, "name": customer.name},
            "design_id": o.design_id,
            "created_at": o.created_at.strftime("%d %b %Y %H:%M"),
            "timeline": [{"status": h.status, "at": h.changed_at.strftime("%d %b %Y %H:%M")} for h in o.history]}


@router.post("", status_code=201)
def place_order(data: OrderIn, user: User = Depends(require_role("customer")), db: Session = Depends(get_db)):
    price = db.query(GarmentPrice).filter(GarmentPrice.tailor_id == data.tailor_id,
                                          GarmentPrice.garment_type == data.garment_type).first()
    if price is None:
        raise HTTPException(status_code=400, detail="This tailor does not offer that garment type")
    if not data.measurements or any(v <= 0 for v in data.measurements.values()):
        raise HTTPException(status_code=400, detail="Measurements must be positive numbers")
    order = Order(customer_id=user.id, tailor_id=data.tailor_id, design_id=data.design_id,
                  garment_type=data.garment_type, price=price.price,
                  measurements=json.dumps(data.measurements), status="Pending")
    order.history.append(OrderStatusHistory(status="Pending"))
    db.add(order)
    db.commit()
    return order_out(order, db)


@router.get("/mine")
def my_orders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role == "customer":
        rows = db.query(Order).filter(Order.customer_id == user.id)
    else:
        rows = db.query(Order).filter(Order.tailor_id == user.tailor_profile.id)
    return [order_out(o, db) for o in rows.order_by(Order.id.desc())]


@router.get("/{order_id}")
def get_order(order_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    o = db.get(Order, order_id)
    if o is None:
        raise HTTPException(status_code=404, detail="Order not found")
    allowed = o.customer_id == user.id or (user.role == "tailor" and o.tailor_id == user.tailor_profile.id)
    if not allowed:
        raise HTTPException(status_code=403, detail="Not your order")
    return order_out(o, db)


@router.post("/{order_id}/status")
def update_status(order_id: int, data: StatusIn, user: User = Depends(require_role("tailor")),
                  db: Session = Depends(get_db)):
    o = db.get(Order, order_id)
    if o is None or o.tailor_id != user.tailor_profile.id:
        raise HTTPException(status_code=404, detail="Order not found")
    # v1.0: the status rules are written inline here.
    if data.action == "accept":
        if o.status != "Pending":
            raise HTTPException(status_code=400, detail="Only pending orders can be accepted")
        o.status = "Accepted"
    elif data.action == "reject":
        if o.status != "Pending":
            raise HTTPException(status_code=400, detail="Only pending orders can be rejected")
        o.status, o.reject_reason = "Rejected", data.reason
    else:
        if o.status not in STAGES or STAGES.index(data.action) != STAGES.index(o.status) + 1:
            raise HTTPException(status_code=400, detail=f"Cannot move from {o.status} to {data.action}")
        o.status = data.action
    o.history.append(OrderStatusHistory(status=o.status))
    db.commit()
    return order_out(o, db)
