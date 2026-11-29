# AquaMedi AI — Phase U8.2 Audit: API Serialization & RFC 8259 Compliance

**Document ID:** `API_SERIALIZATION_VALIDATION.md`  
**Phase:** U8.2 — Manual Integration & Regression Validation  
**Endpoint:** `POST /api/v1/predictions/conformal-interval`  
**Author:** FastAPI Architect & Security Auditor  
**Date:** November 29, 2026  

---

## 1. Executive Summary

This document validates the HTTP transport layer and JSON wire serialization for conformal prediction intervals in AquaMedi AI. Specifically, it audits how infinite or unavailable intervals (triggered when calibration data is inadequate, $k > n$) serialize across the wire to downstream HTTP clients.

In non-compliant systems, serializing Python `float('inf')` can lead to two critical failure modes:
1. Emitting unquoted `Infinity` tokens on the wire, which directly violates the RFC 8259 standard and breaks strict JSON parsers (including browser `JSON.parse()`).
2. Triggering an unhandled 500 Internal Server Error in strict Python JSON encoders configured with `allow_nan=False`.

Our live test harness confirms that the integrated API route serializes safely, remains 100% RFC 8259 compliant, emits zero `Infinity` or `NaN` tokens, and serializes uncalibrated upper bounds cleanly as JSON `null`.

---

## 2. Serialization Pipeline Trace

```mermaid
sequenceDiagram
    autonumber
    actor Client as HTTP Client (Farmer / Extension Officer)
    participant Route as agronomy_routes.py (/conformal-interval)
    participant Model as ConformalPredictor.predict_interval()
    participant Pydantic as Pydantic v2 TypeAdapter / Response Middleware
    participant Starlette as Starlette JSONResponse.render()

    Client->>Route: POST /api/v1/predictions/conformal-interval
    Route->>Model: predict_interval(predicted_demand_m3, farm_area_ha, crop_type)
    
    alt Calibration Data Sufficient (N >= 9)
        Model-->>Route: Return dict with finite floats (lower_bound_m3, upper_bound_m3)
        Route-->>Pydantic: Output Dict[str, Any]
        Pydantic-->>Starlette: Standard JSON serialization
        Starlette-->>Client: HTTP 200 OK: {"status": "SUCCESS", "upper_bound_m3": 95.68}
    else Calibration Data Insufficient (k > n)
        Model-->>Route: Return dict with float('inf') for upper_bound_m3 and interval_width_m3
        Route-->>Pydantic: Output Dict[str, Any] with float('inf')
        Note over Pydantic: TypeAdapter.dump_python(mode='json')<br/>Coerces float('inf') -> None
        Pydantic-->>Starlette: Dict with None values
        Note over Starlette: JSONResponse.render()<br/>json.dumps(allow_nan=False)<br/>Serializes None -> JSON null
        Starlette-->>Client: HTTP 200 OK: {"status": "INSUFFICIENT_CALIBRATION_DATA", "upper_bound_m3": null}
    end
```

---

## 3. Live Endpoint Verification Test Evidence

The endpoint was executed against live test fixtures in `backend/tests/test_conformal_api_serialization.py`:

### 3.1 Normal Calibration Response Payload
```json
{
  "predicted_demand_m3": 50.0,
  "point_prediction_m3": 50.0,
  "lower_bound_m3": 4.32,
  "upper_bound_m3": 95.68,
  "interval_width_m3": 91.36,
  "confidence_level": 0.9,
  "is_critical_stage": true,
  "crop_type": "wheat",
  "coverage_type": "marginal",
  "group_conditional_guarantee": false,
  "calibration_source": "global",
  "calibration_sample_size": 450,
  "fallback_reason": null,
  "status": "SUCCESS",
  "method": "Split Conformal Prediction (Distribution-Free Finite-Sample Guarantee)",
  "interpretation": "With nominal 90% marginal statistical confidence (global calibration, N=450; group-conditional coverage not guaranteed), actual field crop water requirement lies between 4.32 m³ and 95.68 m³."
}
```

### 3.2 Insufficient Calibration Wire Payload
```json
{
  "predicted_demand_m3": 50.0,
  "lower_bound_m3": 0.0,
  "upper_bound_m3": null,
  "interval_width_m3": null,
  "confidence_level": 0.9,
  "is_critical_stage": false,
  "crop_type": "wheat",
  "coverage_type": "unavailable",
  "group_conditional_guarantee": false,
  "calibration_source": null,
  "calibration_sample_size": 5,
  "fallback_reason": "INSUFFICIENT_CALIBRATION_DATA",
  "status": "INSUFFICIENT_CALIBRATION_DATA",
  "method": "Split Conformal Prediction (Distribution-Free Finite-Sample Guarantee)",
  "interpretation": "Calibration sample size is insufficient to guarantee 90% finite-sample coverage."
}
```

### 3.3 Raw Wire Assertions
* `Infinity` token search in raw HTTP response text: **NOT PRESENT**
* `-Infinity` token search in raw HTTP response text: **NOT PRESENT**
* `NaN` token search in raw HTTP response text: **NOT PRESENT**
* Literal `"upper_bound_m3": null`: **VERIFIED PRESENT**
* Response HTTP Status Code: `200 OK`
* Response Content-Type: `application/json`

---

## 4. RBAC & Security Verification

* Unauthorized request without `Authorization: Bearer <token>`: Rejected with `HTTP 401 / 403`.
* Coordinate inputs on `/weather`: Validated against physical bounds `[-90, 90]` and `[-180, 180]`.
* Role-based access control (`require_farmer_or_expert`): Fully preserved and active.
