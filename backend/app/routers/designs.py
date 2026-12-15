"""SS-5 Upload a design image."""
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Design, User
from ..security import require_role

router = APIRouter(prefix="/api/designs", tags=["designs"])

UPLOADS = Path(__file__).resolve().parents[3] / "uploads"
ALLOWED = {"image/jpeg": ".jpg", "image/png": ".png"}
MAX_BYTES = 5 * 1024 * 1024


@router.post("", status_code=201)
async def upload_design(file: UploadFile = File(...), user: User = Depends(require_role("customer")),
                        db: Session = Depends(get_db)):
    if file.content_type not in ALLOWED:
        raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed")
    content = await file.read()
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=400, detail="Image must be 5 MB or smaller")
    name = f"{uuid.uuid4().hex}{ALLOWED[file.content_type]}"
    (UPLOADS / name).write_bytes(content)
    design = Design(customer_id=user.id, filename=file.filename or name, url=f"/uploads/{name}")
    db.add(design)
    db.commit()
    return {"id": design.id, "url": design.url, "filename": design.filename}


@router.get("/mine")
def my_designs(user: User = Depends(require_role("customer")), db: Session = Depends(get_db)):
    return [{"id": d.id, "url": d.url, "filename": d.filename}
            for d in db.query(Design).filter(Design.customer_id == user.id).order_by(Design.id.desc())]


@router.delete("/{design_id}")
def remove_design(design_id: int, user: User = Depends(require_role("customer")), db: Session = Depends(get_db)):
    d = db.get(Design, design_id)
    if d is None or d.customer_id != user.id:
        raise HTTPException(status_code=404, detail="Design not found")
    db.delete(d)
    db.commit()
    return {"detail": "Removed"}
