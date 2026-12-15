"""SS-12: AI tailor recommendations.

A content-based recommender built on scikit-learn (COTS ML library):
  * each tailor becomes a text document (categories, bio, garments offered, portfolio titles, city);
  * the customer becomes a query (search keywords, preferred garment, garments from past orders, city);
  * TF-IDF + cosine similarity measures how well each tailor matches the customer;
  * the final score also rewards high ratings and prices inside the customer's budget.
"""
from dataclasses import dataclass, field
from typing import List, Optional

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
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


def words(text: str) -> set:
    return {w for w in text.lower().replace(",", " ").split() if len(w) > 2 and w not in ENGLISH_STOP_WORDS}


def budget_fit(prices: dict, garment: Optional[str], budget: Optional[int], query: str = "") -> float:
    """1.0 when the relevant price is within budget, falling towards 0 the further above it.

    The relevant price is the one for the garment the customer asked for (by name or by words in the query);
    if none matches, the tailor's cheapest garment is used.
    """
    if not budget or not prices:
        return 0.5
    wanted = words(garment or "") | words(query)
    relevant = [p for g, p in prices.items() if (garment and garment.lower() in g.lower()) or words(g) & wanted]
    relevant = relevant or list(prices.values())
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
        b = budget_fit(t.prices, customer.garment, customer.budget, customer.keywords)
        score = WEIGHTS["text"] * float(sim) + WEIGHTS["rating"] * (t.rating / 5) + WEIGHTS["budget"] * b
        results.append({"tailor_id": t.id, "score": round(score, 3), "match": round(score * 100),
                        "reason": reason(t, customer, float(sim), b)})
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_n]


def reason(t: TailorDoc, c: CustomerProfile, sim: float, b: float) -> str:
    bits = []
    asked = c.keywords if words(c.keywords) else c.query()  # explain with what the customer typed, if anything
    shared = [w for w in dict.fromkeys(asked.lower().split()) if w in words(t.text)]
    if sim > 0 and shared:
        bits.append("Matches " + ", ".join(shared[:3]))
    if c.budget and b == 1.0:
        bits.append(f"within your budget of Rs {c.budget:,}")
    if t.rating >= 4.5:
        bits.append(f"rated {t.rating}")
    if t.id in c.past_tailor_ids:
        bits.append("you ordered here before")
    text = "; ".join(bits)
    return (text[0].upper() + text[1:]) if text else "Popular tailor"
