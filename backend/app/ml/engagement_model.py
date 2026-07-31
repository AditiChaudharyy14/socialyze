"""
Predicts per-post engagement (likes + comments) from features available
before a post goes out - format, caption, and timing - and explains those
predictions with SHAP.

Why a RandomForestRegressor: engagement doesn't respond to these features
linearly (e.g. posting hour matters in a U-shaped way, not "more hour =
more engagement"), and the feature set is small and mixed (one-hots +
counts), which is exactly what tree ensembles handle well without needing
scaling or manual interaction terms. It also plugs directly into SHAP's
TreeExplainer, which computes *exact* Shapley values for tree models in
polynomial time - the model-agnostic KernelExplainer would work on any
model but is slow and only approximate.

Why SHAP at all: a feature-importance list alone ("hour matters most")
doesn't say whether posting at a given hour helps or hurts, or by how
much, for a specific post. SHAP decomposes each individual prediction
into per-feature contributions relative to the model's average
prediction (the "base value"), so you get both a global ranking (mean
absolute SHAP value per feature, across all posts) and a local
explanation ("this post scored +42 engagement above average, and +18 of
that came from being a Reel").

train() / predict() / explain() are the three entry points app/routers/ml.py
calls. Everything the model needs to explain itself later (the training
feature matrix, targets, and lightweight post metadata) is bundled into
the saved artifact alongside the model, so explain() doesn't need a fresh
database query and always reflects exactly what the model was trained on.
"""
import re
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PostMetric

ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "engagement_model.joblib"

# Fixed instead of derived from whatever media types happen to be in the
# database, so the feature matrix has the same columns (and the model the
# same input shape) no matter which formats this account has posted.
MEDIA_TYPES = ["IMAGE", "VIDEO", "CAROUSEL_ALBUM"]

FEATURE_COLUMNS = [f"media_{t}" for t in MEDIA_TYPES] + [
    "caption_length",
    "hashtag_count",
    "hour",
    "day_of_week",
    "is_weekend",
]

FEATURE_LABELS = {
    "media_IMAGE": "Image post",
    "media_VIDEO": "Video/Reel post",
    "media_CAROUSEL_ALBUM": "Carousel post",
    "caption_length": "Caption length (characters)",
    "hashtag_count": "Hashtag count",
    "hour": "Posting hour",
    "day_of_week": "Day of week",
    "is_weekend": "Posted on a weekend",
}

HASHTAG_RE = re.compile(r"#(\w+)")

# Below this many usable (timestamped) posts, metrics are reported
# in-sample (evaluated on the same data the model was fit on) rather than
# on a held-out split, and the response is flagged low_confidence so the
# frontend can say so plainly instead of implying a real R².
LOW_CONFIDENCE_THRESHOLD = 10
# Below this, there isn't even enough data for a stable 80/20 split to be
# worth attempting.
MIN_POSTS_FOR_HOLDOUT = 20


class InsufficientDataError(Exception):
    """Raised when there isn't a single usable (timestamped) post to train on."""


class ModelNotTrainedError(Exception):
    """Raised by predict()/explain() when no artifact has been saved yet."""


def _engagement(post: PostMetric) -> float:
    return float((post.like_count or 0) + (post.comments_count or 0))


def _engineer_features(post: PostMetric) -> dict | None:
    """
    Returns None for posts with no timestamp - hour/day_of_week/is_weekend
    can't be computed for them, and there's no reasonable default that
    wouldn't quietly bias the model (e.g. defaulting to hour=0 would teach
    it that undated posts are "midnight posts").
    """
    if post.timestamp is None:
        return None

    media_type = post.media_type or ""
    caption = post.caption or ""
    row = {f"media_{t}": 1.0 if media_type == t else 0.0 for t in MEDIA_TYPES}
    row["caption_length"] = float(len(caption))
    row["hashtag_count"] = float(len(HASHTAG_RE.findall(caption)))
    row["hour"] = float(post.timestamp.hour)
    row["day_of_week"] = float(post.timestamp.weekday())
    row["is_weekend"] = 1.0 if post.timestamp.weekday() >= 5 else 0.0
    return row


def _build_dataset(db: Session) -> tuple[pd.DataFrame, pd.Series, list[PostMetric]]:
    """
    Returns (X, y, posts) with matching, 0-based-reset indices, so row i of
    X/y always corresponds to posts[i]. Only timestamped posts are included.
    """
    all_posts = db.execute(select(PostMetric).order_by(PostMetric.timestamp)).scalars().all()

    rows, targets, used_posts = [], [], []
    for post in all_posts:
        features = _engineer_features(post)
        if features is None:
            continue
        rows.append(features)
        targets.append(_engagement(post))
        used_posts.append(post)

    X = pd.DataFrame(rows, columns=FEATURE_COLUMNS)
    y = pd.Series(targets, name="engagement")
    return X, y, used_posts


def _safe_r2(y_true: pd.Series, y_pred: np.ndarray) -> float | None:
    """r2_score is undefined when y_true has no variance (e.g. a single sample) - None beats a misleading number."""
    if len(y_true) < 2 or y_true.nunique() < 2:
        return None
    return float(r2_score(y_true, y_pred))


def _post_meta(post: PostMetric, engagement: float) -> dict:
    return {
        "ig_media_id": post.ig_media_id,
        "media_type": post.media_type,
        "caption_preview": (post.caption or "")[:140],
        "timestamp": post.timestamp.isoformat() if post.timestamp else None,
        "engagement": engagement,
    }


def train(db: Session) -> dict:
    """
    Trains a RandomForestRegressor on every timestamped post currently in
    the database, saves it (plus the training data and post metadata SHAP
    needs later) to MODEL_PATH, and returns metrics describing the fit.

    With fewer than LOW_CONFIDENCE_THRESHOLD posts, still trains - a model
    from 4 posts is better than telling the user to come back later - but
    reports in-sample metrics and low_confidence=True rather than
    pretending a held-out split on 4 rows means anything.
    """
    X, y, posts = _build_dataset(db)
    n_posts = len(X)

    if n_posts == 0:
        raise InsufficientDataError(
            "No timestamped posts are stored yet. Run a collection (POST /collect) first."
        )

    low_confidence = n_posts < LOW_CONFIDENCE_THRESHOLD

    if n_posts >= MIN_POSTS_FOR_HOLDOUT:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        evaluation = "holdout"
    else:
        X_train, y_train = X, y
        X_test, y_test = X, y
        evaluation = "in_sample"

    model = RandomForestRegressor(n_estimators=200, random_state=42, min_samples_leaf=1)
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    metrics = {
        "n_posts": n_posts,
        "low_confidence": low_confidence,
        "evaluation": evaluation,
        "r2": _safe_r2(y_test, predictions),
        "mae": float(mean_absolute_error(y_test, predictions)),
        "feature_columns": FEATURE_COLUMNS,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    # Refit on the full dataset for the artifact that actually serves
    # predictions - the train/test split above is only for honest metrics,
    # not for throwing away usable training data in the shipped model.
    final_model = RandomForestRegressor(n_estimators=200, random_state=42, min_samples_leaf=1)
    final_model.fit(X, y)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": final_model,
            "feature_columns": FEATURE_COLUMNS,
            "X": X,
            "y": y,
            "post_meta": [_post_meta(post, eng) for post, eng in zip(posts, y)],
            "metrics": metrics,
        },
        MODEL_PATH,
    )

    return metrics


def _load_bundle() -> dict:
    if not MODEL_PATH.exists():
        raise ModelNotTrainedError("No trained model yet - call POST /ml/train first.")
    return joblib.load(MODEL_PATH)


def predict(features: dict) -> float:
    """
    features is a dict keyed by FEATURE_COLUMNS (e.g. {"media_VIDEO": 1.0,
    "hour": 18.0, ...}); any column left out defaults to 0.0. Returns the
    predicted total engagement (likes + comments) as a float.
    """
    bundle = _load_bundle()
    row = pd.DataFrame([{col: features.get(col, 0.0) for col in bundle["feature_columns"]}])
    return float(bundle["model"].predict(row)[0])


def explain() -> dict:
    """
    Loads the saved model and its training data, runs SHAP's TreeExplainer
    (exact for tree ensembles - no sampling/approximation involved), and
    returns:
      - feature_importance: mean absolute SHAP value per feature across
        every training post, ranked descending - "on average, how much
        does this feature move a prediction, in either direction".
      - top_post: the single best-performing training post, with its
        prediction decomposed into base_value (the model's average
        prediction over all training posts) + one signed contribution per
        feature that sums exactly to that post's predicted engagement.
    """
    bundle = _load_bundle()
    model = bundle["model"]
    X: pd.DataFrame = bundle["X"]
    y: pd.Series = bundle["y"]
    post_meta: list[dict] = bundle["post_meta"]
    metrics: dict = bundle["metrics"]

    explainer = shap.TreeExplainer(model)
    explanation = explainer(X)
    shap_values = explanation.values  # (n_posts, n_features)
    base_value = float(np.asarray(explanation.base_values).reshape(-1)[0])

    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    feature_importance = sorted(
        (
            {
                "feature": col,
                "label": FEATURE_LABELS.get(col, col),
                "mean_abs_shap": float(mean_abs_shap[i]),
            }
            for i, col in enumerate(bundle["feature_columns"])
        ),
        key=lambda row: row["mean_abs_shap"],
        reverse=True,
    )

    top_idx = int(np.argmax(y.to_numpy()))
    top_shap_row = shap_values[top_idx]
    contributions = sorted(
        (
            {
                "feature": col,
                "label": FEATURE_LABELS.get(col, col),
                "feature_value": float(X.iloc[top_idx][col]),
                "shap_value": float(top_shap_row[i]),
            }
            for i, col in enumerate(bundle["feature_columns"])
        ),
        key=lambda row: abs(row["shap_value"]),
        reverse=True,
    )

    top_post = {
        **post_meta[top_idx],
        "base_value": base_value,
        "predicted_engagement": float(base_value + top_shap_row.sum()),
        "contributions": contributions,
    }

    return {
        "feature_importance": feature_importance,
        "top_post": top_post,
        "n_posts": metrics["n_posts"],
        "low_confidence": metrics["low_confidence"],
        "trained_at": metrics["trained_at"],
    }
