"""SS-9 Chat with tailor (text messages, polled by the client)."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Message, User
from ..schemas import MessageIn
from ..security import current_user

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", status_code=201)
def send(data: MessageIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    other = db.get(User, data.receiver_id)
    if other is None or other.id == user.id or other.role == user.role:
        raise HTTPException(status_code=400, detail="You can only chat between a customer and a tailor")
    msg = Message(sender_id=user.id, receiver_id=other.id, text=data.text.strip())
    db.add(msg)
    db.commit()
    return {"id": msg.id}


@router.get("/conversations")
def conversations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    msgs = db.query(Message).filter(or_(Message.sender_id == user.id, Message.receiver_id == user.id)) \
        .order_by(Message.sent_at.desc()).all()
    seen, out = set(), []
    for m in msgs:
        other_id = m.receiver_id if m.sender_id == user.id else m.sender_id
        if other_id in seen:
            continue
        seen.add(other_id)
        out.append({"user_id": other_id, "name": db.get(User, other_id).name, "last": m.text})
    return out


@router.get("/{other_id}")
def history(other_id: int, after: Optional[int] = None, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    q = db.query(Message).filter(or_(
        (Message.sender_id == user.id) & (Message.receiver_id == other_id),
        (Message.sender_id == other_id) & (Message.receiver_id == user.id)))
    if after:
        q = q.filter(Message.id > after)
    return [{"id": m.id, "mine": m.sender_id == user.id, "text": m.text, "at": m.sent_at.strftime("%H:%M")}
            for m in q.order_by(Message.id)]
