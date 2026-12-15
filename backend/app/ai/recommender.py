"""SS-12: AI tailor recommendations.

A content-based recommender built on scikit-learn (COTS ML library):
  * each tailor becomes a text document (categories, bio, garments offered, portfolio titles, city);
  * the customer becomes a query (search keywords, preferred garment, garments from past orders, city);
  * TF-IDF + cosine similarity measures how well each tailor matches the customer;
  * the final score also rewards high ratings and prices inside the customer's budget.
"""
from dataclasses import dataclass, field
from typing import List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

WEIGHTS = {"text": 0.6, "rating": 0.25, "budget": 0.15}


@dataclass
class TailorDoc:
    id: int
    name: str
    text: str
    rating: float
    prices: dict  # garment_type -> price


@dataclass
class CustomerProfile:
    keywords: str = ""
    garment: Optional[str] = None
    budget: Optional[int] = None
    city: Optional[str] = None
    past_garments: List[str] = field(default_factory=list)
    past_tailor_ids: List[int] = field(default_factory=list)

    def query(self) -> str:
        parts = [self.keywords, self.garment or "", self.city or ""] + self.past_garments
        return " ".join(p for p in parts if p).lower()


def budget_fit(prices: dict, garment: Optional[str], budget: Optional[int]) -> float:
    """1.0 when the relevant price is within budget, falling towards 0 the further above it."""
    if not budget or not prices:
        return 0.5
    relevant = [p for g, p in prices.items() if garment and garment.lower() in g.lower()] or list(prices.values())
    price = min(relevant)
    if price <= budget:
        return 1.0
    return max(0.0, 1 - (price - budget) / budget)


def recommend(tailors: List[TailorDoc], customer: CustomerProfile, top_n: int = 5) -> List[dict]:
    if not tailors:
        return []
    query = customer.query()
    if query.strip():
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        matrix = vec.fit_transform([t.text.lower() for t in tailors] + [query])
        sims = cosine_similarity(matrix[-1], matrix[:-1]).ravel()
    else:
        sims = [0.0] * len(tailors)

    results = []
    for t, sim in zip(tailors, sims):
        b = budget_fit(t.prices, customer.garment, customer.budget)
        score = WEIGHTS["text"] * float(sim) + WEIGHTS["rating"] * (t.rating / 5) + WEIGHTS["budget"] * b
        results.append({"tailor_id": t.id, "score": round(score, 3), "match": round(score * 100),
                        "reason": reason(t, customer, float(sim), b)})
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_n]


def reason(t: TailorDoc, c: CustomerProfile, sim: float, b: float) -> str:
    bits = []
    words = [w for w in c.query().split() if len(w) > 2 and w in t.text.lower()]
    if sim > 0 and words:
        bits.append("matches " + ", ".join(dict.fromkeys(words[:3])))
    if c.budget and b == 1.0:
        bits.append(f"within your budget of Rs {c.budget:,}")
    if t.rating >= 4.5:
        bits.append(f"rated {t.rating}")
    if t.id in c.past_tailor_ids:
        bits.append("you ordered here before")
    return "; ".join(bits).capitalize() or "Popular tailor"
