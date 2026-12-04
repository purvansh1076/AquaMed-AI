"""Regression tests for the model-selection policy (Phase 2 remediation).

The trainer previously chose between RandomForest and XGBoost by comparing
**test-set** MAE, which leaks the test split into model selection. These tests
pin the corrected contract:

* selection uses validation metrics only;
* test metrics cannot influence the decision, even when they favour the loser;
* the persisted metadata records the criterion and both validation scores.
"""

from __future__ import annotations

import json

import pytest

from app.ml.trainer import (
    DEPLOYED_MODEL_NAME,
    SELECTION_METRIC,
    SELECTION_SPLIT,
    ModelMetrics,
    ModelResult,
    run_training_pipeline,
    select_best_model,
)


def _metrics(mae: float, split: str) -> ModelMetrics:
    return ModelMetrics(mae=mae, rmse=mae * 1.5, r2=0.9, n_samples=100, split=split)


def _result(name: str, val_mae: float, test_mae: float) -> ModelResult:
    return ModelResult(
        model_name=name,
        train_metrics=_metrics(val_mae / 2, "train"),
        val_metrics=_metrics(val_mae, "val"),
        test_metrics=_metrics(test_mae, "test"),
    )


class TestSelectBestModel:
    def test_picks_lower_validation_mae(self):
        rf = _result("RandomForest", val_mae=10.0, test_mae=30.0)
        xgb = _result("XGBoost", val_mae=12.0, test_mae=5.0)
        assert select_best_model(rf, xgb) == "RandomForest"

    def test_test_metrics_cannot_override_validation(self):
        """The candidate that wins on test but loses on validation must lose."""
        rf = _result("RandomForest", val_mae=20.0, test_mae=1.0)
        xgb = _result("XGBoost", val_mae=5.0, test_mae=99.0)
        assert select_best_model(rf, xgb) == "XGBoost"

    def test_test_metrics_may_be_absent_at_selection_time(self):
        rf = ModelResult(model_name="RandomForest", val_metrics=_metrics(8.0, "val"))
        xgb = ModelResult(model_name="XGBoost", val_metrics=_metrics(9.0, "val"))
        assert select_best_model(rf, xgb) == "RandomForest"

    def test_missing_validation_metrics_is_an_error(self):
        rf = ModelResult(model_name="RandomForest", test_metrics=_metrics(1.0, "test"))
        xgb = _result("XGBoost", val_mae=9.0, test_mae=9.0)
        with pytest.raises(ValueError, match="validation metrics"):
            select_best_model(rf, xgb)

    def test_selection_constants_never_reference_test(self):
        assert SELECTION_SPLIT == "val"
        assert SELECTION_METRIC == "mae"
        assert DEPLOYED_MODEL_NAME in ("XGBoost", "RandomForest")


class TestSelectionMetadataPersisted:
    @pytest.fixture(scope="class")
    def artifacts(self, tmp_path_factory):
        model_dir = tmp_path_factory.mktemp("selection_models")
        return run_training_pipeline(
            n_samples=600,
            seed=42,
            model_dir=model_dir,
            save_artifacts=True,
            rf_params={"n_estimators": 30},
            xgb_params={
                "n_estimators": 50,
                "learning_rate": 0.1,
                "verbosity": 0,
                "early_stopping_rounds": 5,
                "eval_metric": "rmse",
            },
        ), model_dir

    def test_metadata_declares_no_test_leakage(self, artifacts):
        result, _ = artifacts
        sel = result.selection
        assert sel["selection_split"] == "val"
        assert sel["criterion"] == "val_mae"
        assert sel["test_split_used_for_selection"] is False
        assert sel["test_split_role"] == "final_evaluation_only"

    def test_metadata_matches_validation_scores(self, artifacts):
        result, _ = artifacts
        sel = result.selection
        scores = sel["validation_scores"]
        expected = "RandomForest" if scores["RandomForest"] <= scores["XGBoost"] else "XGBoost"
        assert sel["validation_selected_model"] == expected
        assert result.best_model_name == expected

    def test_metadata_declares_the_deployed_model(self, artifacts):
        result, _ = artifacts
        sel = result.selection
        assert sel["deployed_model"] == DEPLOYED_MODEL_NAME
        assert sel["deployed_model_matches_selection"] == (
            sel["validation_selected_model"] == DEPLOYED_MODEL_NAME
        )

    def test_json_contains_selection_block(self, artifacts):
        _, model_dir = artifacts
        with open(model_dir / "evaluation_results.json", encoding="utf-8") as fh:
            data = json.load(fh)
        assert data["selection"]["test_split_used_for_selection"] is False
        assert data["best_model"] == data["selection"]["validation_selected_model"]

    def test_test_metrics_still_reported(self, artifacts):
        result, _ = artifacts
        for model_result in (result.rf_result, result.xgb_result):
            assert model_result.test_metrics is not None
            assert model_result.test_metrics.split == "test"
            assert model_result.test_metrics.n_samples > 0
