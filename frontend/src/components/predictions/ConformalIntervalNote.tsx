import React from 'react';
import { formatWater } from '../../utils/formatters';
import type { ConformalInterval } from '../../types/api';

export const CONFORMAL_UNAVAILABLE_MESSAGE =
  'Prediction interval unavailable because calibration data is insufficient.';

export const COVERAGE_BASIS_TEXT: Record<string, string> = {
  group_specific:
    'Group-specific calibration; coverage depends on within-group exchangeability.',
  marginal_fallback:
    'Using pooled/global calibration; group-specific coverage is not established.',
  marginal: 'Nominal marginal coverage target under empirical calibration.',
};

/**
 * Appended whenever the interval carries no formal finite-sample guarantee.
 * Area-scaled calibration; model-selection-exposed. Under empirical calibration,
 * no distribution-free finite-sample guarantee is claimed.
 */
export const NO_GUARANTEE_SUFFIX =
  'Area-scaled calibration; model-selection-exposed. Under empirical calibration, no distribution-free finite-sample guarantee is claimed.';

const GUARANTEE_FREE_STATUSES = new Set([
  'heuristic_area_scaled_no_finite_sample_guarantee',
  'empirical_calibration_model_selection_exposed',
  'empirical_calibration_provenance_unverified',
  'unverified',
]);

/** True when bounds must not be presented as an interval. */
export const isIntervalUnavailable = (interval: ConformalInterval): boolean => {
  if (interval.status === 'INSUFFICIENT_CALIBRATION_DATA') return true;
  if (interval.guarantee_status === 'unavailable') return true;
  if (interval.coverage_type === 'unavailable') return true;

  const upper = interval.upper_bound_m3;
  if (upper === null || upper === undefined) return true;
  if (typeof upper === 'number' && !Number.isFinite(upper)) return true;
  return false;
};

export interface ConformalIntervalNoteProps {
  interval?: ConformalInterval | null;
  /** When true renders as a standalone block; default is inline */
  block?: boolean;
}

/**
 * Renders the conformal prediction interval as a structured visual element.
 *
 * Distinguishes:
 * - Marginal coverage vs group-specific calibration vs pooled fallback
 * - Unavailable state (insufficient calibration)
 * - No formal finite-sample guarantee (area-scaled, model-selection-exposed)
 *
 * Never implies a single prediction has a 90% probability of containing the
 * true value. Never represents empirical coverage as a formal guarantee.
 */
export const ConformalIntervalNote: React.FC<ConformalIntervalNoteProps> = ({
  interval,
  block = false,
}) => {
  if (!interval) return null;

  if (isIntervalUnavailable(interval)) {
    return (
      <span
        className={`conformal-interval-block unavailable${block ? ' conformal-interval-block--block' : ''}`}
        data-testid="conformal-interval-note"
        data-state="unavailable"
        title={CONFORMAL_UNAVAILABLE_MESSAGE}
        style={block ? { display: 'flex', marginLeft: 0, marginTop: '8px' } : undefined}
      >
        <span className="conformal-interval-label">Interval</span>
        <span className="conformal-interval-unavailable-msg">
          {CONFORMAL_UNAVAILABLE_MESSAGE}
        </span>
      </span>
    );
  }

  const coverageType = interval.coverage_type ?? 'marginal';
  const noGuarantee =
    typeof interval.guarantee_status === 'string' &&
    GUARANTEE_FREE_STATUSES.has(interval.guarantee_status);
  const level =
    typeof interval.confidence_level === 'number'
      ? `${Math.round(interval.confidence_level * 100)}% Interval`
      : 'Interval';

  const basisText = COVERAGE_BASIS_TEXT[coverageType] ?? COVERAGE_BASIS_TEXT.marginal;

  const tooltipText = [
    basisText,
    noGuarantee ? NO_GUARANTEE_SUFFIX : null,
  ]
    .filter(Boolean)
    .join(' ');

  const blockStyle: React.CSSProperties | undefined = block
    ? { display: 'flex', marginLeft: 0, marginTop: '8px' }
    : undefined;

  return (
    <span
      className={`conformal-interval-block${noGuarantee ? ' no-guarantee' : ' available'}${block ? ' conformal-interval-block--block' : ''}`}
      data-testid="conformal-interval-note"
      data-state={coverageType}
      title={tooltipText}
      style={blockStyle}
    >
      <span className="conformal-interval-label">{level}</span>
      <span className="conformal-interval-range">
        {formatWater(interval.lower_bound_m3)} &ndash; {formatWater(interval.upper_bound_m3)}
      </span>
      <span className="conformal-interval-basis">
        {basisText}
        {noGuarantee && ` ${NO_GUARANTEE_SUFFIX}`}
      </span>
      {noGuarantee && (
        <span
          className="conformal-interval-warning-badge"
          aria-label="No finite-sample guarantee"
        >
          &#9888;
        </span>
      )}
    </span>
  );
};
