import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import {
  CONFORMAL_UNAVAILABLE_MESSAGE,
  ConformalIntervalNote,
  isIntervalUnavailable,
} from '../components/predictions/ConformalIntervalNote';
import type { ConformalInterval } from '../types/api';

const base: ConformalInterval = {
  confidence_level: 0.9,
  coverage_type: 'marginal',
  status: 'SUCCESS',
  guarantee_status: 'heuristic_area_scaled_no_finite_sample_guarantee',
  calibration_sample_size: 450,
  calibration_partition: 'val',
  threshold_units: 'm3_absolute_residual',
};

const renderNote = (interval?: ConformalInterval | null) =>
  render(<ConformalIntervalNote interval={interval} />);

describe('ConformalIntervalNote — finite interval', () => {
  it('renders both bounds and the marginal coverage basis', () => {
    renderNote({ ...base, lower_bound_m3: 52.1, upper_bound_m3: 97.9 });

    const note = screen.getByTestId('conformal-interval-note');
    expect(note).toHaveAttribute('data-state', 'marginal');
    expect(note).toHaveTextContent('90%');
    expect(note).toHaveTextContent('52.1 m³');
    expect(note).toHaveTextContent('97.9 m³');
    expect(note).toHaveTextContent(
      'Nominal marginal coverage target under empirical calibration.'
    );
  });

  it('states that no finite-sample guarantee is claimed for the served interval', () => {
    renderNote({ ...base, lower_bound_m3: 52.1, upper_bound_m3: 97.9 });

    const text = screen.getByTestId('conformal-interval-note').textContent ?? '';
    expect(text).toContain('no distribution-free finite-sample guarantee is claimed');
    expect(text).toContain('model-selection-exposed');
    expect(text.toLowerCase()).not.toContain('guaranteed');
  });

  it('omits the no-guarantee caveat for a nominal exchangeability claim', () => {
    renderNote({
      ...base,
      guarantee_status: 'nominal_exchangeability_assumed',
      lower_bound_m3: 10,
      upper_bound_m3: 20,
    });

    expect(screen.getByTestId('conformal-interval-note')).not.toHaveTextContent(
      'no distribution-free finite-sample guarantee is claimed'
    );
  });

  it('adds the no-guarantee caveat to an uncertified caller-supplied calibration', () => {
    renderNote({
      ...base,
      guarantee_status: 'empirical_calibration_provenance_unverified',
      lower_bound_m3: 10,
      upper_bound_m3: 20,
    });

    const text = screen.getByTestId('conformal-interval-note').textContent ?? '';
    expect(text).toContain('no distribution-free finite-sample guarantee is claimed');
    expect(text.toLowerCase()).not.toContain('guaranteed');
  });

  it('adds the no-guarantee caveat when calibration provenance is unverified', () => {
    renderNote({
      ...base,
      guarantee_status: 'unverified',
      calibration_sample_size: null,
      lower_bound_m3: 10,
      upper_bound_m3: 20,
    });

    const text = screen.getByTestId('conformal-interval-note').textContent ?? '';
    expect(text).toContain('no distribution-free finite-sample guarantee is claimed');
    expect(text.toLowerCase()).not.toContain('guaranteed to contain');
  });

  it('omits the percentage when confidence_level is missing', () => {
    renderNote({ ...base, confidence_level: undefined, lower_bound_m3: 1, upper_bound_m3: 2 });

    expect(screen.getByTestId('conformal-interval-note')).not.toHaveTextContent('90%');
  });

  it('defaults to marginal wording when coverage_type is missing', () => {
    renderNote({ ...base, coverage_type: undefined, lower_bound_m3: 1, upper_bound_m3: 2 });

    expect(screen.getByTestId('conformal-interval-note')).toHaveTextContent(
      'Nominal marginal coverage'
    );
  });

  it('does not assert individual-prediction probability language', () => {
    renderNote({ ...base, lower_bound_m3: 10, upper_bound_m3: 20 });

    const text = screen.getByTestId('conformal-interval-note').textContent ?? '';
    expect(text.toLowerCase()).not.toContain('probability');
    expect(text.toLowerCase()).not.toContain('guaranteed to contain');
  });
});

describe('ConformalIntervalNote — nullable bounds', () => {
  it('renders the unavailable message for a null upper bound', () => {
    renderNote({
      ...base,
      status: 'SUCCESS',
      lower_bound_m3: 0,
      upper_bound_m3: null,
    });

    const note = screen.getByTestId('conformal-interval-note');
    expect(note).toHaveAttribute('data-state', 'unavailable');
    expect(note).toHaveTextContent(CONFORMAL_UNAVAILABLE_MESSAGE);
  });

  it('renders the unavailable message for a missing upper bound', () => {
    renderNote({ ...base, lower_bound_m3: 0 });

    expect(screen.getByTestId('conformal-interval-note')).toHaveTextContent(
      CONFORMAL_UNAVAILABLE_MESSAGE
    );
  });

  it('renders the unavailable message for a non-finite upper bound', () => {
    renderNote({ ...base, lower_bound_m3: 0, upper_bound_m3: Infinity });

    const note = screen.getByTestId('conformal-interval-note');
    expect(note).toHaveTextContent(CONFORMAL_UNAVAILABLE_MESSAGE);
    expect(note).not.toHaveTextContent('Infinity');
  });
});

describe('ConformalIntervalNote — insufficient calibration', () => {
  it('renders the unavailable message for the INSUFFICIENT_CALIBRATION_DATA status', () => {
    renderNote({
      ...base,
      status: 'INSUFFICIENT_CALIBRATION_DATA',
      coverage_type: 'unavailable',
      guarantee_status: 'unavailable',
      lower_bound_m3: 0,
      upper_bound_m3: null,
    });

    const note = screen.getByTestId('conformal-interval-note');
    expect(note).toHaveAttribute('data-state', 'unavailable');
    expect(note).toHaveTextContent(
      'Prediction interval unavailable because calibration data is insufficient.'
    );
    expect(note).not.toHaveTextContent('m³');
  });

  it('treats guarantee_status=unavailable as unavailable even with numeric bounds', () => {
    renderNote({
      ...base,
      guarantee_status: 'unavailable',
      coverage_type: 'unavailable',
      lower_bound_m3: 1,
      upper_bound_m3: 2,
    });

    expect(screen.getByTestId('conformal-interval-note')).toHaveTextContent(
      CONFORMAL_UNAVAILABLE_MESSAGE
    );
  });
});

describe('ConformalIntervalNote — calibration basis', () => {
  it('labels group-specific calibration and its exchangeability caveat', () => {
    renderNote({
      ...base,
      coverage_type: 'group_specific',
      group_conditional_guarantee: true,
      lower_bound_m3: 40,
      upper_bound_m3: 60,
    });

    const note = screen.getByTestId('conformal-interval-note');
    expect(note).toHaveAttribute('data-state', 'group_specific');
    expect(note).toHaveTextContent(
      'Group-specific calibration; coverage depends on within-group exchangeability.'
    );
    expect(note).toHaveTextContent('40.0 m³');
  });

  it('labels pooled/global fallback as not establishing group coverage', () => {
    renderNote({
      ...base,
      coverage_type: 'marginal_fallback',
      fallback_reason: 'INSUFFICIENT_GROUP_SAMPLE_SIZE',
      lower_bound_m3: 30,
      upper_bound_m3: 70,
    });

    const note = screen.getByTestId('conformal-interval-note');
    expect(note).toHaveAttribute('data-state', 'marginal_fallback');
    expect(note).toHaveTextContent(
      'Using pooled/global calibration; group-specific coverage is not established.'
    );
  });

  it('preserves fallback reasons for the caller without inventing text', () => {
    const interval: ConformalInterval = {
      ...base,
      coverage_type: 'marginal_fallback',
      fallback_reason: 'UNKNOWN_GROUP',
      lower_bound_m3: 30,
      upper_bound_m3: 70,
    };

    expect(interval.fallback_reason).toBe('UNKNOWN_GROUP');
    renderNote(interval);
    expect(screen.getByTestId('conformal-interval-note')).toBeInTheDocument();
  });
});

describe('ConformalIntervalNote — absent interval', () => {
  it('renders nothing when the interval is null', () => {
    const { container } = renderNote(null);
    expect(container).toBeEmptyDOMElement();
  });

  it('renders nothing when the interval is undefined', () => {
    const { container } = renderNote(undefined);
    expect(container).toBeEmptyDOMElement();
  });
});

describe('isIntervalUnavailable', () => {
  it('returns false only for a finite, successful interval', () => {
    expect(isIntervalUnavailable({ ...base, lower_bound_m3: 1, upper_bound_m3: 2 })).toBe(false);
  });

  it.each([
    ['status', { status: 'INSUFFICIENT_CALIBRATION_DATA' as const }],
    ['coverage_type', { coverage_type: 'unavailable' as const }],
    ['upper_bound_m3', { upper_bound_m3: null }],
  ])('returns true when %s marks unavailability', (_label, override) => {
    expect(
      isIntervalUnavailable({ ...base, lower_bound_m3: 1, upper_bound_m3: 2, ...override })
    ).toBe(true);
  });
});
