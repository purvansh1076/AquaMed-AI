"""Regression tests for shipped-artifact loading and the `base_score` workaround.

Background
----------
``backend/data/models/xgb_model.joblib`` was serialized by an older XGBoost
release. Unpickled under XGBoost 2.x, the booster's ``base_score`` silently
falls back to 0.5 instead of the training target mean (~214.18 m^3), which
shifts every prediction down by roughly 214 m^3. ``trainer.load_model()``
detects the fallback and restores the parameter in memory.

These tests pin that behaviour against the *shipped* artifact (not a freshly
trained one) and assert that production inference reaches the model only
through the patched loader. They never write, retrain or replace artifacts.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pytest

from app.config import get_settings
from app.ml.data_generator import SyntheticDataGenerator
from app.ml.feature_engineering import (
    engineer_features,
    get_feature_matrix,
    train_val_test_split,
)
from app.ml.trainer import load_encoders, load_model

# Training target mean recorded with the shipped artifacts. The unpatched
# XGBoost default is 0.5, so any value near this proves the calibration ran.
EXPECTED_BASE_SCORE = 214.17618
BASE_SCORE_TOLERANCE = 0.5



def _model_dir() -> Path:
    return get_settings().model_dir_path


def _shipped_xgb_path() -> Path:
    path = _model_dir() / "xgb_model.joblib"
    if not path.exists():
        pytest.skip(f"Shipped XGBoost artifact not present at {path}")
    return path


def _read_base_score(model) -> float:
    """Return the booster's effective base_score as a float."""
    booster = model.get_booster()
    config = json.loads(booster.save_config())
    raw = (
        config.get("learner", {})
        .get("learner_model_param", {})
        .get("base_score", "0.5")
    )
    token = str(raw).strip().strip("[]").split()
    return float(token[0]) if token else 0.5


@pytest.fixture(scope="module")
def feature_matrix():
    """A small engineered feature matrix built with the shipped encoders."""
    encoders = load_encoders(_model_dir())
    gen = SyntheticDataGenerator(seed=42)
    df = gen.generate_dataset(n_samples=120)
    _, _, test_df = train_val_test_split(df, seed=42)
    eng = engineer_features(test_df, encoders)
    X, y = get_feature_matrix(eng, require_target=True)
    return X, y


class TestShippedArtifactCalibration:
    """The shipped booster must predict at its trained scale after loading."""

    def test_load_model_restores_training_base_score(self):
        model = load_model(_model_dir(), "XGBoost")
        base_score = _read_base_score(model)

        assert base_score > 1.0, (
            f"base_score is {base_score} — the XGBoost 2.x unpickling fallback "
            "was not calibrated, so predictions are shifted by ~214 m^3"
        )
        assert abs(base_score - EXPECTED_BASE_SCORE) < BASE_SCORE_TOLERANCE, (
            f"base_score {base_score} does not match the recorded training "
            f"target mean {EXPECTED_BASE_SCORE}"
        )

    def test_shipped_artifact_predicts_at_trained_scale(self, feature_matrix):
        X, y = feature_matrix
        model = load_model(_model_dir(), "XGBoost")
        preds = model.predict(X).astype(float)

        assert preds.shape == (X.shape[0],)
        assert np.all(np.isfinite(preds)), "non-finite predictions from shipped artifact"
        # An uncalibrated load lands near -28 m^3 (mean), i.e. far below 150.
        assert float(preds.mean()) > 150.0, (
            f"mean prediction {preds.mean():.2f} m^3 — the base_score fallback "
            "looks active"
        )
        mae = float(np.mean(np.abs(preds - y)))
        assert mae < 30.0, f"MAE {mae:.2f} m^3 against generated targets is implausible"

    def test_raw_joblib_load_would_be_off_scale(self, feature_matrix):
        """Documents *why* the workaround exists.

        If a future XGBoost release fixes deserialisation, the raw load becomes
        correct and the guard is skipped rather than failed — but as long as it
        reports the 0.5 default, predictions must differ by ~214 m^3.
        """
        X, _ = feature_matrix
        raw = joblib.load(_shipped_xgb_path())
        raw_base = _read_base_score(raw)
        if raw_base >= 1.0:
            pytest.skip(
                f"raw joblib.load() already yields base_score={raw_base}; "
                "the 2.x fallback no longer applies to this artifact"
            )

        patched = load_model(_model_dir(), "XGBoost")
        shift = float(np.mean(patched.predict(X)) - np.mean(raw.predict(X)))
        assert shift > 100.0, (
            f"patched-vs-raw prediction shift is only {shift:.2f} m^3; the "
            "base_score workaround is not doing what it claims"
        )

    def test_load_model_is_idempotent(self, feature_matrix):
        """Repeated loads must not compound or drift the calibration."""
        X, _ = feature_matrix
        first = load_model(_model_dir(), "XGBoost").predict(X)
        second = load_model(_model_dir(), "XGBoost").predict(X)
        np.testing.assert_allclose(first, second, rtol=0.0, atol=1e-9)


class TestProductionPathUsesPatchedLoader:
    """Production inference must never deserialise the model itself."""

    def test_from_artifacts_routes_through_load_model(self, monkeypatch):
        from app.ml import trainer as trainer_module
        from app.ml.predictor import WaterDemandPredictor

        calls: list[str] = []
        real_load_model = trainer_module.load_model

        def recording_load_model(model_dir, model_name="XGBoost"):
            calls.append(model_name)
            return real_load_model(model_dir, model_name=model_name)

        monkeypatch.setattr(trainer_module, "load_model", recording_load_model)
        predictor = WaterDemandPredictor.from_artifacts(_model_dir(), "XGBoost")

        assert calls == ["XGBoost"], (
            "WaterDemandPredictor.from_artifacts() did not load the model "
            f"through trainer.load_model (calls={calls}); a raw joblib.load "
            "would skip the base_score calibration"
        )
        assert predictor._model is not None

    #: ``app/ml/trainer.py`` *is* the patched loader, so it is the one module
    #: allowed to deserialise the model and encoder files.
    LOADER_MODULE = "app/ml/trainer.py"
    #: Offline candidate-v3 shadow path: ``NOT_PROMOTED`` and disabled by
    #: default (``ENABLE_CANDIDATE_V3_SHADOW=False``).
    SHADOW_ADAPTER = "app/ml/candidate_v3_shadow_adapter.py"

    ALLOWED_RAW_LOADERS = frozenset({LOADER_MODULE, SHADOW_ADAPTER})

    #: A scan that suddenly walks far fewer files than the package contains
    #: would pass vacuously, so the traversal is width-checked.
    MIN_MODULES_SCANNED = 20

    def test_no_raw_deserialisation_in_production_modules(self):
        """Walk every module under ``app/`` so a new inference path cannot be missed.

        The previous version of this guard scanned a hard-coded file list, which
        would silently ignore any newly added prediction module. Scanning the
        package recursively inverts that: new code is covered by default and an
        exemption has to be written down explicitly.
        """
        backend_root = Path(__file__).resolve().parents[1]
        app_root = backend_root / "app"
        assert app_root.is_dir(), f"app package not found at {app_root}"

        offenders = []
        scanned = 0
        for path in sorted(app_root.rglob("*.py")):
            rel = path.relative_to(backend_root).as_posix()
            scanned += 1
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                if ("joblib.load" in line or "pickle.load" in line) and rel not in self.ALLOWED_RAW_LOADERS:
                    offenders.append(f"{rel}:{lineno}: {stripped}")

        assert scanned >= self.MIN_MODULES_SCANNED, (
            f"only {scanned} modules scanned under {app_root}; the guard would "
            "pass vacuously"
        )
        assert not offenders, (
            "application code must load models through trainer.load_model(), "
            "not raw deserialisation (add an explicit exemption only if the "
            "artifact genuinely does not need base_score calibration):\n"
            + "\n".join(offenders)
        )

    def test_shadow_adapter_exemption_is_still_needed(self):
        """If the adapter is refactored, its exemption must not linger silently."""
        path = Path(__file__).resolve().parents[1] / self.SHADOW_ADAPTER
        assert path.exists(), f"exempted module {self.SHADOW_ADAPTER} no longer exists"
        assert "joblib.load" in path.read_text(encoding="utf-8"), (
            f"{self.SHADOW_ADAPTER} no longer performs raw deserialisation; "
            "remove it from ALLOWED_RAW_LOADERS"
        )

    def test_shadow_path_is_disabled_by_default(self):
        """The exempted raw loader must stay off the default request path."""
        from app.config import Settings

        field = Settings.model_fields["enable_candidate_v3_shadow"]
        assert field.default is False, (
            "the raw-loading shadow adapter would run on default requests if "
            f"enable_candidate_v3_shadow defaulted to {field.default!r}"
        )
