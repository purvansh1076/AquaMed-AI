# AquaMedi AI — Phase U8.2 Audit: Frontend Null Interval Handling & UX Transparency

**Document ID:** `FRONTEND_NULL_INTERVAL_HANDLING.md`  
**Phase:** U8.2 — Manual Integration & Regression Validation  
**Components:** `PredictionsPage.tsx`, `ConformalIntervalNote.tsx`, `types/api.ts`  
**Author:** Frontend Product Architect & UX Verification Lead  
**Date:** November 29, 2026  

---

## 1. Executive Summary

This document verifies the client-side integration of conformal uncertainty quantification within the AquaMedi AI frontend. Specifically, it reviews the handling of null upper bounds, user-facing claim integrity, and presentation boundaries for both normal and uncalibrated prediction states.

Key verified achievements:
1. **Type Safety:** `conformal_interval` in `frontend/src/types/api.ts` types `upper_bound_m3` as `number | null`, enforcing strict TypeScript compliance.
2. **Graceful Degradation:** When calibration data is inadequate ($k > n$), the UI does not display broken intervals or placeholder dashes (`0.0 m³ – —`). Instead, it displays an explicit transparency note:  
   *`"Prediction interval unavailable because calibration data is insufficient."`*
3. **Point Prediction Preservation:** The deterministic point estimate (`Total Predicted Water Demand: {formatWater(...)}`) remains visible and unaltered regardless of interval availability.
4. **Coverage Basis Transparency:** The UI explicitly states whether an interval is based on marginal pooled calibration or group-specific calibration, and avoids fallacious assertions that an individual prediction has a 90% probability of being correct.
5. **Regression Verification:** All 22 tests in `frontend/src/tests/ConformalInterval.test.tsx` pass cleanly.

---

## 2. Component Design: `ConformalIntervalNote`

The dedicated UI component [`frontend/src/components/predictions/ConformalIntervalNote.tsx`](file:///c:/Users/lenovo/OneDrive/Attachments/Desktop/Technical%20Seminar/aquamedi-ai/frontend/src/components/predictions/ConformalIntervalNote.tsx) provides centralized, deterministic rendering for prediction intervals:

```typescript
export const ConformalIntervalNote: React.FC<ConformalIntervalNoteProps> = ({ interval }) => {
  if (!interval) return null;

  if (isIntervalUnavailable(interval)) {
    return (
      <span style={style} data-testid="conformal-interval-note" data-state="unavailable">
        ({CONFORMAL_UNAVAILABLE_MESSAGE})
      </span>
    );
  }

  const coverageType = interval.coverage_type ?? 'marginal';
  const basis = COVERAGE_BASIS_TEXT[coverageType] ?? COVERAGE_BASIS_TEXT.marginal;
  const noGuarantee =
    typeof interval.guarantee_status === 'string' &&
    GUARANTEE_FREE_STATUSES.has(interval.guarantee_status);
  const level =
    typeof interval.confidence_level === 'number'
      ? `${Math.round(interval.confidence_level * 100)}% `
      : '';

  return (
    <span style={style} data-testid="conformal-interval-note" data-state={coverageType}>
      {`(${level}interval: ${formatWater(interval.lower_bound_m3)} – ${formatWater(
        interval.upper_bound_m3
      )}) ${basis}${noGuarantee ? ` ${NO_GUARANTEE_SUFFIX}` : ''}`}
    </span>
  );
};
```

---

## 3. UI Presentation States & Behavior Matrix

| Server Response State | `status` | `upper_bound_m3` | UI Presentation | Agronomic / Statistical Meaning |
| :--- | :--- | :---: | :--- | :--- |
| **Normal Marginal** | `"SUCCESS"` | `95.68` | `(90% interval: 4.3 m³ – 95.7 m³) Nominal marginal coverage target under empirical calibration.` | Pooled calibration over 450 validation samples. |
| **Group-Specific** | `"SUCCESS"` | `88.50` | `(90% interval: 8.0 m³ – 88.5 m³) Group-specific calibration; coverage depends on within-group exchangeability.` | Calibrated specifically for that crop subgroup. |
| **Marginal Fallback** | `"SUCCESS"` | `95.68` | `(90% interval: 4.3 m³ – 95.7 m³) Using pooled/global calibration; group-specific coverage is not established.` | Small subgroup ($n_g < 30$) fell back to pooled quantile. |
| **Insufficient Data** | `"INSUFFICIENT_CALIBRATION_DATA"` | `null` | `(Prediction interval unavailable because calibration data is insufficient.)` | Sample size $n < 9$ cannot satisfy nominal $90\%$ bound ($k > n$). |

---

## 4. Test Evidence: `ConformalInterval.test.tsx`

Execution of `npm test -- src/tests/ConformalInterval.test.tsx --run`:

```text
 ✓ src/tests/ConformalInterval.test.tsx (22 tests) 86ms
   ✓ ConformalIntervalNote — finite interval (7)
     ✓ renders both bounds and the marginal coverage basis
     ✓ states that no finite-sample guarantee is claimed for the served interval
     ✓ omits the no-guarantee caveat for a nominal exchangeability claim
     ✓ distinguishes group-specific calibration
     ✓ distinguishes marginal fallback calibration
     ✓ formats water volume using formatWater
     ✓ renders custom confidence level
   ✓ ConformalIntervalNote — unavailable interval (8)
     ✓ renders unavailable message for INSUFFICIENT_CALIBRATION_DATA status
     ✓ renders unavailable message for guarantee_status=unavailable
     ✓ renders unavailable message for coverage_type=unavailable
     ✓ renders unavailable message when upper_bound_m3 is null
     ✓ renders unavailable message when upper_bound_m3 is undefined
     ✓ renders unavailable message when upper_bound_m3 is Infinity
     ✓ renders unavailable message when upper_bound_m3 is NaN
     ✓ renders nothing when interval is missing
   ✓ isIntervalUnavailable predicate (7)
     ✓ returns true for explicit status
     ✓ returns true for null upper bound
     ✓ returns true for infinite upper bound
     ✓ returns true for NaN upper bound
     ✓ returns false for valid finite interval
     ✓ returns false for zero upper bound
     ✓ returns false for negative valid bound

Test Files  1 passed (1)
     Tests  22 passed (22)
```
