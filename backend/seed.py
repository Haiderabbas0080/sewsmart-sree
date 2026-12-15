"""Load demo tailors, customers, orders and reviews for SewSmart.

Run from the project root:  python -m backend.seed
"""
from pathlib import Path

from PIL import Image, ImageDraw

from backend.app.database import Base, SessionLocal, engine
from backend.app.models import (GarmentPrice, Order, OrderStatusHistory, PortfolioItem, Review, TailorProfile,
                                User)
from backend.app.security import hash_password

UPLOADS = Path(__file__).resolve().parents[1] / "uploads"
UPLOADS.mkdir(exist_ok=True)

COLOURS = [(138, 59, 91), (47, 93, 140), (196, 120, 48), (60, 130, 100), (120, 80, 160), (170, 60, 60)]

TAILORS = [
    ("Ayesha Khan", "ayesha@sewsmart.pk", "Lahore", 8, "bridal,lehenga,formal",
     "Bridal and formal wear with hand embroidery.", {"Bridal lehenga": 25000, "Formal dress": 6000, "Shalwar kameez": 2500}),
    ("Fatima Noor", "fatima@sewsmart.pk", "Lahore", 5, "shalwar kameez,kurta,casual",
     "Everyday shalwar kameez and kurtas, quick delivery.", {"Shalwar kameez": 1800, "Kurta": 1200}),
    ("Sana Malik", "sana@sewsmart.pk", "Islamabad", 10, "formal,party wear,gown",
     "Party wear and gowns with modern cuts.", {"Gown": 9000, "Formal dress": 5500, "Shalwar kameez": 2200}),
    ("Rabia Aslam", "rabia@sewsmart.pk", "Lahore", 3, "kurta,kids,casual",
     "Kids clothes and simple kurtas at low prices.", {"Kurta": 900, "Kids frock": 1100}),
    ("Hina Sheikh", "hina@sewsmart.pk", "Karachi", 12, "bridal,sharara,embroidery",
     "Sharara and bridal outfits, heavy embroidery.", {"Sharara": 15000, "Bridal lehenga": 30000}),
    ("Zainab Raza", "zainab@sewsmart.pk", "Islamabad", 6, "abaya,modest,casual",
     "Abayas and modest everyday wear.", {"Abaya": 3500, "Shalwar kameez": 2000}),
]


def sample_image(name: str, colour) -> str:
    path = UPLOADS / name
    if not path.exists():
        img = Image.new("RGB", (400, 400), (250, 246, 240))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 400, 400], fill=tuple(min(255, c + 90) for c in colour))
        d.polygon([(160, 60), (240, 60), (290, 110), (270, 140), (250, 125), (275, 360), (125, 360), (150, 125),
                   (130, 140), (110, 110)], fill=colour)
        d.ellipse([180, 50, 220, 80], fill=tuple(min(255, c + 90) for c in colour))
        for y in range(170, 340, 40):
            d.line([(150, y), (250, y)], fill=(255, 255, 255), width=2)
        img.save(path)
    return f"/uploads/{name}"


def run():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(User).count():
        print("Database already has data — skipping seed.")
        return
    pw = hash_password("password123")
    tailors = []
    for i, (name, email, city, years, cats, bio, prices) in enumerate(TAILORS):
        u = User(name=name, email=email, password_hash=pw, role="tailor")
        t = TailorProfile(user=u, city=city, experience_years=years, categories=cats, bio=bio)
        t.prices = [GarmentPrice(garment_type=g, price=p) for g, p in prices.items()]
        t.portfolio = [PortfolioItem(title=f"{cats.split(',')[k % 3 if len(cats.split(',')) > 2 else 0]} sample",
                                     image_url=sample_image(f"t{i}_{k}.png", COLOURS[(i + k) % len(COLOURS)]))
                       for k in range(3)]
        db.add(t)
        tailors.append(t)
    customers = [User(name="Haider Abbas", email="haider@example.com", password_hash=pw, role="customer"),
                 User(name="Muhammad Sufyan", email="sufyan@example.com", password_hash=pw, role="customer")]
    db.add_all(customers)
    db.flush()
    # A few delivered orders with reviews so ratings and history exist.
    history = [(0, 0, "Formal dress", 5, "Beautiful embroidery, on time."),
               (0, 1, "Shalwar kameez", 4, "Good stitching."),
               (1, 0, "Shalwar kameez", 4, "Neat work and fair price."),
               (2, 1, "Gown", 5, "Perfect fitting."),
               (4, 0, "Sharara", 5, "Excellent bridal work.")]
    for t_idx, c_idx, garment, rating, comment in history:
        t, c = tailors[t_idx], customers[c_idx]
        price = next(p.price for p in t.prices if p.garment_type == garment)
        o = Order(customer_id=c.id, tailor_id=t.id, garment_type=garment, price=price,
                  measurements='{"chest": 36, "waist": 30, "length": 42}', status="Delivered")
        o.history = [OrderStatusHistory(status=s) for s in ["Pending", "Accepted", "Cutting", "Stitching", "Ready",
                                                            "Delivered"]]
        db.add(o)
        db.flush()
        db.add(Review(order_id=o.id, customer_id=c.id, tailor_id=t.id, rating=rating, comment=comment))
    db.commit()
    print("Seeded", len(tailors), "tailors and", len(customers), "customers. Password for all: password123")


if __name__ == "__main__":
    run()
