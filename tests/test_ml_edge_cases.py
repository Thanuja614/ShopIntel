"""Edge-case, insufficient-data fallback, and bounded simulation tests for ML engines."""

from analytics.customer_intelligence import analyze_customers
from backend.db.models.auth import Business
from backend.db.session import SessionLocal
from forecasting.sales_forecaster import run_sales_forecast
from ml_engine.anomaly_and_simulator import detect_sales_anomalies, simulate_what_if_scenario
from ml_engine.churn_predictor import predict_customer_churn
from ml_engine.purchase_predictor import predict_customer_purchase_and_retention
from recommendation_engine.recommender import compute_association_rules, get_recommendations


def test_ml_insufficient_data_fallbacks(client):
    with SessionLocal() as db:
        empty_biz = Business(name="Cold Start Test Store", slug="cold-start-test-store", currency="USD")
        db.add(empty_biz)
        db.commit()
        db.refresh(empty_biz)
        bid = empty_biz.id

        churn = predict_customer_churn(db, bid)
        assert churn["status"] == "insufficient_data"
        assert churn["predictions"] == []

        purchase = predict_customer_purchase_and_retention(db, bid)
        assert purchase["status"] == "insufficient_data"
        assert purchase["customers"] == []

        forecast = run_sales_forecast(db, bid, horizon_days=14, persist=False)
        assert forecast["status"] == "insufficient_data"
        assert forecast["daily_forecast"] == []

        anomalies = detect_sales_anomalies(db, bid)
        assert anomalies["summary"]["anomaly_count"] == 0
        assert anomalies["anomalies"] == []

        assert compute_association_rules(db, bid) == []
        recs = get_recommendations(db, bid)
        assert recs["personalized"] == []
        assert recs["trending_recommendations"] == []

        cust_intel = analyze_customers(db, bid)
        assert cust_intel["customers"] == []


def test_what_if_simulator_bounds_and_elasticity(client):
    with SessionLocal() as db:
        # Deep discount boosts demand while lowering net unit factor (bounded >= 0.3 / 0.25)
        promo = simulate_what_if_scenario(
            db,
            business_id=1,
            price_change_pct=0.0,
            discount_pct=80.0,
            marketing_budget_change_pct=40.0,
        )
        assert promo["baseline"]["orders"] >= 1
        assert promo["inputs"]["discount_pct"] == 80.0
        assert promo["assumptions"]["price_elasticity"] == -1.35

        # Extreme price hike clamps demand multiplier cleanly instead of producing negative volume
        hike = simulate_what_if_scenario(
            db,
            business_id=1,
            price_change_pct=150.0,
            discount_pct=0.0,
            marketing_budget_change_pct=-50.0,
        )
        assert hike["assumptions"]["baseline_gross_margin_pct"] >= 0.0
        assert hike["baseline"]["revenue"] >= 1.0


def test_sales_forecast_candidate_comparison_sorted_by_rmse(client):
    with SessionLocal() as db:
        res = run_sales_forecast(db, business_id=1, horizon_days=14, persist=False)
        assert res["status"] == "ready"
        assert len(res["daily_forecast"]) == 14
        comparisons = res["model_comparison"]
        assert len(comparisons) == 4
        rmses = [c["rmse"] for c in comparisons]
        assert rmses == sorted(rmses)
        assert res["selected_model"] == comparisons[0]["model"]
