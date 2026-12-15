"""SS-3 Browse and filter tailors, SS-4 View tailor profile and portfolio, SS-12 AI recommendations."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..ai.recommender import CustomerProfile, TailorDoc, recommend
from ..models import GarmentPrice, Order, PortfolioItem, Review, TailorProfile, User
from ..schemas import TailorProfileIn
from ..security import require_role

router = APIRouter(prefix="/api/tailors", tags=["tailors"])


def rating_of(db: Session, tailor_id: int):
    rows = db.query(Review.rating).filter(Review.tailor_id == tailor_id).all()
    if not rows:
        return 0.0, 0
    return round(sum(r[0] for r in rows) / len(rows), 1), len(rows)


def summary(db: Session, t: TailorProfile) -> dict:
    avg, count = rating_of(db, t.id)
    start = min((p.price for p in t.prices), default=0)
    return {"id": t.id, "name": t.user.name, "city": t.city, "experience_years": t.experience_years,
            "categories": [c for c in t.categories.split(",") if c], "starting_price": start,
            "rating": avg, "review_count": count}


@router.get("")
def browse(q: Optional[str] = None, city: Optional[str] = None, min_price: Optional[int] = None,
           max_price: Optional[int] = None, db: Session = Depends(get_db)):
    tailors = db.query(TailorProfile).join(User).all()
    result = []
    for t in tailors:
        s = summary(db, t)
        text = f"{s['name']} {t.categories} {t.bio}".lower()
        if q and q.lower() not in text:
            continue
        if city and city.lower() != t.city.lower():
            continue
        if min_price is not None and s["starting_price"] < min_price:
            continue
        if max_price is not None and s["starting_price"] > max_price:
            continue
        result.append(s)
    return result


@router.get("/recommended")
def recommended(q: str = "", garment: Optional[str] = None, budget: Optional[int] = None, city: Optional[str] = None,
                user: User = Depends(require_role("customer")), db: Session = Depends(get_db)):
    """SS-12: top 5 tailors for this customer. Returns [] on any AI error so browsing (SS-3) still works."""
    try:
        past = db.query(Order).filter(Order.customer_id == user.id).all()
        customer = CustomerProfile(keywords=q, garment=garment, budget=budget, city=city,
                                   past_garments=[o.garment_type for o in past],
                                   past_tailor_ids=[o.tailor_id for o in past])
        docs = []
        for t in db.query(TailorProfile).all():
            text = " ".join([t.categories.replace(",", " "), t.bio, t.city,
                             " ".join(p.garment_type for p in t.prices), " ".join(p.title for p in t.portfolio)])
            docs.append(TailorDoc(id=t.id, name=t.user.name, text=text, rating=rating_of(db, t.id)[0],
                                  prices={p.garment_type: p.price for p in t.prices}))
        ranked = recommend(docs, customer)
        by_id = {t.id: t for t in db.query(TailorProfile).filter(TailorProfile.id.in_([r["tailor_id"] for r in ranked]))}
        return [{**summary(db, by_id[r["tailor_id"]]), "match": r["match"], "reason": r["reason"]} for r in ranked]
    except Exception:  # fallback: never break the browse screen
        logging.exception("Recommendation failed")
        return []


@router.get("/me/profile")
def my_profile(user: User = Depends(require_role("tailor")), db: Session = Depends(get_db)):
    return profile(user.tailor_profile.id, db)


@router.get("/{tailor_id}")
def profile(tailor_id: int, db: Session = Depends(get_db)):
    t = db.get(TailorProfile, tailor_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Tailor not found")
    data = summary(db, t)
    data.update({
        "user_id": t.user_id,
        "bio": t.bio,
        "prices": [{"garment_type": p.garment_type, "price": p.price} for p in t.prices],
        "portfolio": [{"title": p.title, "image_url": p.image_url} for p in t.portfolio],
        "reviews": [{"rating": r.rating, "comment": r.comment, "date": r.created_at.strftime("%d %b %Y")}
                    for r in db.query(Review).filter(Review.tailor_id == t.id).order_by(Review.created_at.desc())],
    })
    return data


@router.put("/me/profile")
def update_my_profile(data: TailorProfileIn, user: User = Depends(require_role("tailor")), db: Session = Depends(get_db)):
    t = user.tailor_profile
    t.city, t.experience_years, t.bio = data.city, data.experience_years, data.bio
    t.categories = ",".join(c.strip().lower() for c in data.categories if c.strip())
    t.prices = [GarmentPrice(garment_type=g, price=p) for g, p in data.prices.items()]
    db.commit()
    return summary(db, t)


@router.post("/me/portfolio")
def add_portfolio(title: str, image_url: str, user: User = Depends(require_role("tailor")), db: Session = Depends(get_db)):
    user.tailor_profile.portfolio.append(PortfolioItem(title=title, image_url=image_url))
    db.commit()
    return {"detail": "Added"}
