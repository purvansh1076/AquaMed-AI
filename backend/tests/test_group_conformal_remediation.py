import math
import numpy as np
import pytest

from app.ml.conformal_predictor import ConformalPredictor
from app.ml.group_conformal import GroupConformalPredictor


def test_finite_sample_level_small():
    gcp = GroupConformalPredictor(confidence_level=0.90)
    # n=10 -> ceil(11*0.9)/10 = ceil(9.9)/10 = 10/10 = 1.0
    assert gcp._finite_sample_quantile_level(10, 0.10) == 1.0


def test_finite_sample_level_large():
    gcp = GroupConformalPredictor(confidence_level=0.90)
    n = 100
    level = gcp._finite_sample_quantile_level(n, 0.10)
    k = math.ceil((n + 1) * 0.90)
    assert abs(level - k / n) < 1e-12


def test_finite_sample_level_insufficient_sample_size():
    """
    CP-01 verification: When n < (1 - alpha) / alpha, k = ceil((n+1)(1-alpha)) > n.
    The theoretical order statistic does not exist within the finite sample.
    The function MUST return None instead of erroneously clamping to 1.0.
    """
    gcp = GroupConformalPredictor(confidence_level=0.90)
    alpha = 0.10
    # For alpha=0.10, threshold is n < (0.90 / 0.10) = 9
    for n in [0, 1, 2, 3, 4, 5, 6, 7, 8]:
        level = gcp._finite_sample_quantile_level(n, alpha)
        k = gcp._finite_sample_order_statistic_index(n, alpha)
        assert level is None, f"Expected None for n={n}, got {level}"
        assert k is None, f"Expected None for order statistic index at n={n}, got {k}"


def test_finite_sample_level_exact_boundary():
    """
    Boundary verification: n = (1 - alpha) / alpha = 9 for alpha=0.10.
    k = ceil((9 + 1) * 0.90) = ceil(9.0) = 9.
    Since k <= n, order statistic exists and level is 9 / 9 = 1.0.
    """
    gcp = GroupConformalPredictor(confidence_level=0.90)
    alpha = 0.10
    k = gcp._finite_sample_order_statistic_index(9, alpha)
    level = gcp._finite_sample_quantile_level(9, alpha)
    assert k == 9
    assert level == 1.0


def test_finite_sample_level_various_alphas():
    """Verify CP-01 threshold formula across different miscoverage levels alpha."""
    gcp = GroupConformalPredictor()
    
    # alpha = 0.05 (95% confidence): threshold is (1 - 0.05) / 0.05 = 19
    assert gcp._finite_sample_order_statistic_index(18, 0.05) is None
    assert gcp._finite_sample_quantile_level(18, 0.05) is None
    assert gcp._finite_sample_order_statistic_index(19, 0.05) == 19
    assert gcp._finite_sample_quantile_level(19, 0.05) == 1.0

    # alpha = 0.20 (80% confidence): threshold is (1 - 0.20) / 0.20 = 4
    assert gcp._finite_sample_order_statistic_index(3, 0.20) is None
    assert gcp._finite_sample_quantile_level(3, 0.20) is None
    assert gcp._finite_sample_order_statistic_index(4, 0.20) == 4
    assert gcp._finite_sample_quantile_level(4, 0.20) == 1.0


def test_insufficient_calibration_data_predict_interval():
    """Verify that when calibration sample size is insufficient (k > n), status indicates insufficiency."""
    gcp = GroupConformalPredictor(confidence_level=0.90, min_group_size=5)
    # Only 5 samples total (n=5 < 9 for alpha=0.10)
    residuals = np.array([5.0, 10.0, 15.0, 20.0, 25.0])
    scales = np.ones_like(residuals)
    groups = np.array(["a"] * 5)
    gcp.calibrate(residuals, scales, groups)

    # Both global and group have n=5 < 9, so no finite quantile can be computed
    iv = gcp.predict_interval(100.0, farm_area_ha=1.0, group="a")
    assert iv["status"] == "INSUFFICIENT_CALIBRATION_DATA"
    assert iv["coverage_type"] == "unavailable"
    assert iv["group_conditional_guarantee"] is False
    assert iv["lower_bound_m3"] == 0.0
    assert math.isinf(iv["upper_bound_m3"])
    assert math.isinf(iv["interval_width_m3"])


def test_group_conformal_unknown_group_fallback():
    gcp = GroupConformalPredictor(min_group_size=5)
    # 10 samples >= 9, so global calibration succeeds
    residuals = np.array([5.0] * 10)
    scales = np.ones_like(residuals)
    groups = np.array(["a"] * 10)
    gcp.calibrate(residuals, scales, groups)
    iv = gcp.predict_interval(100.0, farm_area_ha=1.0, group="unknown")
    assert iv["lower_bound_m3"] <= 100.0 <= iv["upper_bound_m3"]
    # CP-02 transparency assertions
    assert iv["coverage_type"] == "marginal_fallback"
    assert iv["group_conditional_guarantee"] is False
    assert iv["calibration_source"] == "global"
    assert iv["fallback_reason"] == "UNKNOWN_GROUP"
    assert iv["status"] == "SUCCESS"


def test_group_conformal_undersized_group_fallback():
    """Verify metadata when group exists in data but n_g < min_group_size."""
    gcp = GroupConformalPredictor(min_group_size=15)
    residuals = np.array([5.0] * 20 + [15.0] * 10)
    scales = np.ones_like(residuals)
    groups = np.array(["dominant"] * 20 + ["minority"] * 10)
    gcp.calibrate(residuals, scales, groups)

    iv = gcp.predict_interval(100.0, farm_area_ha=1.0, group="minority")
    assert iv["coverage_type"] == "marginal_fallback"
    assert iv["group_conditional_guarantee"] is False
    assert iv["calibration_source"] == "global"
    assert iv["fallback_reason"] == "INSUFFICIENT_GROUP_SAMPLE_SIZE"
    assert iv["status"] == "SUCCESS"


def test_group_conformal_no_group_specified():
    """Verify metadata when group is None."""
    gcp = GroupConformalPredictor(min_group_size=5)
    residuals = np.array([10.0] * 20)
    scales = np.ones_like(residuals)
    groups = np.array(["a"] * 20)
    gcp.calibrate(residuals, scales, groups)

    iv = gcp.predict_interval(100.0, farm_area_ha=1.0, group=None)
    assert iv["coverage_type"] == "marginal_fallback"
    assert iv["group_conditional_guarantee"] is False
    assert iv["calibration_source"] == "global"
    assert iv["fallback_reason"] == "NO_GROUP_SPECIFIED"
    assert iv["status"] == "SUCCESS"


def test_group_conformal_group_specific_guarantee():
    """Verify metadata when group has sufficient samples n_g >= min_group_size."""
    gcp = GroupConformalPredictor(min_group_size=30)
    residuals = np.array([10.0] * 35 + [25.0] * 35)
    scales = np.ones_like(residuals)
    groups = np.array(["groupA"] * 35 + ["groupB"] * 35)
    gcp.calibrate(residuals, scales, groups)

    iv_a = gcp.predict_interval(150.0, farm_area_ha=1.0, group="groupA")
    assert iv_a["coverage_type"] == "group_specific"
    assert iv_a["group_conditional_guarantee"] is True
    assert iv_a["calibration_source"] == "group"
    assert iv_a["fallback_reason"] is None
    assert iv_a["status"] == "SUCCESS"
    assert "group-specific calibration for 'groupA'" in iv_a["interpretation"]


def test_exact_discrete_order_statistic_vs_interpolation():
    """Verify that discrete order statistic s_{(k)} is chosen rather than interpolated values."""
    scores = np.array([10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0])
    alpha = 0.10
    # For n=10, alpha=0.10, k = ceil(11 * 0.90) = 10 -> s_{(10)} = 100.0
    q, n, k = GroupConformalPredictor._compute_conformal_quantile(scores, alpha)
    assert n == 10
    assert k == 10
    assert q == 100.0


def test_ties_and_non_finite_scores():
    """Verify tie handling and filtering of non-finite inputs."""
    scores = np.array([5.0, 5.0, 5.0, 10.0, 10.0, 10.0, 20.0, 20.0, 20.0, np.nan, np.inf])
    alpha = 0.10
    # Clean length is 9 -> k = ceil(10 * 0.90) = 9 -> s_{(9)} = 20.0
    q, n, k = GroupConformalPredictor._compute_conformal_quantile(scores, alpha)
    assert n == 9
    assert k == 9
    assert q == 20.0


def test_conformal_predictor_transparency_metadata():
    """Verify global ConformalPredictor attaches transparency metadata."""
    cp = ConformalPredictor()
    iv = cp.predict_interval(point_prediction_m3=50.0, farm_area_ha=1.0, growth_stage="flowering")
    assert iv["coverage_type"] == "marginal"
    assert iv["group_conditional_guarantee"] is False
    assert iv["calibration_source"] == "global"
    assert iv["calibration_sample_size"] == 450
    assert iv["fallback_reason"] is None
    assert iv["status"] == "SUCCESS"
    # U8.2: the served interval multiplies an absolute-residual quantile by the
    # area scale s(A), which is outside the strict split-conformal construction.
    # It is therefore reported as a heuristic, not as a finite-sample guarantee,
    # so the older "marginal statistical confidence" wording was replaced.
    assert iv["guarantee_status"] == "heuristic_area_scaled_no_finite_sample_guarantee"
    assert iv["threshold_units"] == "m3_absolute_residual"
    assert iv["calibration_partition"] == "val"
    assert iv["required_calibration_size"] == 9
    assert "marginal target" in iv["interpretation"]

