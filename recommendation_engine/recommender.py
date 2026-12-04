"""Association rule mining, item-based collaborative filtering, and trend-weighted recommendations."""

from collections import defaultdict
from itertools import combinations
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session, joinedload

from backend.db.models.catalog import Product
from backend.db.models.commerce import Order, OrderItem


def compute_association_rules(db: Session, business_id: int, min_support: float = 0.01) -> List[Dict[str, Any]]:
    """Mine frequently purchased together product pairs with support, confidence, and lift."""
    orders = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .filter(Order.business_id == business_id)
        .all()
    )
    total_baskets = len(orders)
    if total_baskets == 0:
        return []

    item_counts: dict[int, int] = defaultdict(int)
    pair_counts: dict[tuple[int, int], int] = defaultdict(int)
    prod_names: dict[int, str] = {}

    for o in orders:
        unique_pids = sorted({i.product_id for i in o.items})
        for i in o.items:
            if i.product:
                prod_names[i.product_id] = i.product.name
        for pid in unique_pids:
            item_counts[pid] += 1
        for a, b in combinations(unique_pids, 2):
            pair_counts[(a, b)] += 1

    rules: List[Dict[str, Any]] = []
    for (a, b), co_count in pair_counts.items():
        support = co_count / total_baskets
        if support < min_support:
            continue
        conf_a_to_b = co_count / max(item_counts[a], 1)
        conf_b_to_a = co_count / max(item_counts[b], 1)
        prob_b = item_counts[b] / total_baskets
        prob_a = item_counts[a] / total_baskets
        lift_a_to_b = conf_a_to_b / max(prob_b, 1e-6)
        lift_b_to_a = conf_b_to_a / max(prob_a, 1e-6)

        if lift_a_to_b >= 1.05:
            rules.append(
                {
                    "antecedent_id": a,
                    "antecedent_name": prod_names.get(a, f"SKU #{a}"),
                    "consequent_id": b,
                    "consequent_name": prod_names.get(b, f"SKU #{b}"),
                    "co_occurrences": co_count,
                    "support": round(support, 4),
                    "confidence": round(conf_a_to_b, 4),
                    "lift": round(lift_a_to_b, 2),
                }
            )
        if lift_b_to_a >= 1.05:
            rules.append(
                {
                    "antecedent_id": b,
                    "antecedent_name": prod_names.get(b, f"SKU #{b}"),
                    "consequent_id": a,
                    "consequent_name": prod_names.get(a, f"SKU #{a}"),
                    "co_occurrences": co_count,
                    "support": round(support, 4),
                    "confidence": round(conf_b_to_a, 4),
                    "lift": round(lift_b_to_a, 2),
                }
            )

    rules.sort(key=lambda r: (r["lift"], r["confidence"]), reverse=True)
    return rules[:30]


def get_recommendations(
    db: Session,
    business_id: int,
    customer_id: Optional[int] = None,
    product_id: Optional[int] = None,
    limit: int = 8,
) -> Dict[str, Any]:
    """Generate personalized, similar-product, trending, and frequently-bought-together recommendations."""
    products = (
        db.query(Product)
        .options(joinedload(Product.category))
        .filter(Product.business_id == business_id, Product.is_active.is_(True))
        .all()
    )
    orders = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.business_id == business_id)
        .all()
    )

    if not products:
        return {
            "personalized": [],
            "similar_products": [],
            "trending_recommendations": [],
            "frequently_bought_together": [],
        }

    prod_ids = [p.id for p in products]
    pid_to_idx = {pid: i for i, pid in enumerate(prod_ids)}
    prod_map = {p.id: p for p in products}

    # Build Customer x Product purchase matrix
    cust_ids = sorted({o.customer_id for o in orders})
    cid_to_idx = {cid: i for i, cid in enumerate(cust_ids)}
    matrix = np.zeros((max(len(cust_ids), 1), len(prod_ids)), dtype=float)
    prod_popularity: dict[int, int] = defaultdict(int)

    for o in orders:
        c_idx = cid_to_idx.get(o.customer_id)
        for item in o.items:
            p_idx = pid_to_idx.get(item.product_id)
            if c_idx is not None and p_idx is not None:
                matrix[c_idx, p_idx] += item.quantity
            prod_popularity[item.product_id] += item.quantity

    # Item-item cosine similarity
    item_sim = cosine_similarity(matrix.T) if len(cust_ids) > 0 else np.eye(len(prod_ids))

    def _serialize(p: Product, score: float, reason: str) -> Dict[str, Any]:
        return {
            "product_id": p.id,
            "sku": p.sku,
            "name": p.name,
            "category": p.category.name if p.category else "General",
            "unit_price": p.unit_price,
            "rating_avg": p.rating_avg,
            "score": round(float(score), 3),
            "reason": reason,
        }

    # 1. Trending recommendations (popularity + rating)
    max_pop = max(prod_popularity.values(), default=1)
    trending = sorted(
        products,
        key=lambda p: (prod_popularity.get(p.id, 0) / max_pop) * 0.75 + (p.rating_avg / 5.0) * 0.25,
        reverse=True,
    )
    trending_recs = [
        _serialize(
            p,
            (prod_popularity.get(p.id, 0) / max_pop) * 0.75 + (p.rating_avg / 5.0) * 0.25,
            f"High recent demand ({prod_popularity.get(p.id, 0)} units sold)",
        )
        for p in trending[:limit]
    ]

    # 2. Personalized recommendations for customer_id
    personalized_recs: List[Dict[str, Any]] = []
    if customer_id is not None and customer_id in cid_to_idx:
        c_vec = matrix[cid_to_idx[customer_id]]
        scores = item_sim @ c_vec
        purchased_mask = c_vec > 0
        ranked_indices = np.argsort(scores)[::-1]
        for idx in ranked_indices:
            if purchased_mask[idx]:
                continue
            p = products[idx]
            pop_boost = (prod_popularity.get(p.id, 0) / max_pop) * 0.2
            personalized_recs.append(
                _serialize(p, scores[idx] + pop_boost, "Matched to customer purchase history & item similarity")
            )
            if len(personalized_recs) >= limit:
                break
    if not personalized_recs:
        personalized_recs = [
            {**rec, "reason": "Top-performing personalized fallback based on category popularity"}
            for rec in trending_recs[:limit]
        ]

    # 3. Similar products for product_id (or top product)
    target_pid = product_id if product_id in pid_to_idx else trending[0].id
    t_idx = pid_to_idx[target_pid]
    target_prod = prod_map[target_pid]
    sim_scores = item_sim[t_idx]
    similar_list: List[tuple[Product, float]] = []
    for idx, sim_val in enumerate(sim_scores):
        cand = products[idx]
        if cand.id == target_pid:
            continue
        cat_bonus = 0.25 if cand.category_id == target_prod.category_id else 0.0
        similar_list.append((cand, float(sim_val) + cat_bonus))
    similar_list.sort(key=lambda x: x[1], reverse=True)
    similar_recs = [
        _serialize(p, sc, f"Similar to {target_prod.name} (collaborative + category match)")
        for p, sc in similar_list[:limit]
    ]

    # 4. Association rules (Frequently Bought Together)
    rules = compute_association_rules(db, business_id)

    return {
        "personalized": personalized_recs,
        "similar_products": similar_recs,
        "trending_recommendations": trending_recs,
        "frequently_bought_together": rules[:12],
    }

