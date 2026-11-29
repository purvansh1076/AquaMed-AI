import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { TrendingUp, Cpu, Info, Users, ArrowRight } from 'lucide-react';
import { useScenario } from '../context/ScenarioContext';
import { ShapFeatureChart } from '../components/charts/ShapFeatureChart';
import { formatWater, capitalize } from '../utils/formatters';
import { Badge } from '../components/common/Badge';
import { AgronomicComparisonCard } from '../components/pipeline/AgronomicComparisonCard';
import { CustomFarmPredictor } from '../components/pipeline/CustomFarmPredictor';
import { ConformalIntervalNote } from '../components/predictions/ConformalIntervalNote';

export const PredictionsPage: React.FC = () => {
  const { scenarioResult } = useScenario();
  const [selectedFarmerId, setSelectedFarmerId] = useState<string | null>(null);

  const predictions = scenarioResult?.predictions || [];
  const explanations = scenarioResult?.explanations;
  const farmers = scenarioResult?.farmers;

  const activeFarmerId = selectedFarmerId || predictions[0]?.farmer_id || '';
  const activePrediction = predictions.find((p) => p.farmer_id === activeFarmerId) || predictions[0];
  const activeExplanation = explanations?.prediction_explanations?.find(
    (pe) => pe.farmer_id === activeFarmerId
  );
  const activeFarmerAgent = farmers?.find(
    (f) => (f as { farmer_id: string }).farmer_id === activeFarmerId
  ) as Record<string, unknown> | undefined;

  return (
    <div>
      {/* Page Heading */}
      <div className="page-heading">
        <h1 className="page-title">ML Water Demand Predictions</h1>
        <p className="page-description">
          XGBoost-based crop evapotranspiration estimation from 22 agronomic features.
          Run live inference on a custom farm profile below, or inspect synthetic
          scenario demonstration records.
        </p>
      </div>

      {/* Model Architecture Panel — static offline training reference */}
      <div className="model-benchmark-panel">
        <div className="model-benchmark-header">
          <div className="model-benchmark-title">
            <Cpu size={16} style={{ color: 'var(--color-primary)' }} />
            Model Architecture — Offline Training Reference
          </div>
          <span className="provenance-pill static-reference">STATIC REFERENCE VALUES</span>
        </div>

        <div className="model-benchmark-metrics">
          <div className="model-metric-cell">
            <div className="model-metric-cell-label">Primary model</div>
            <div className="model-metric-cell-value" style={{ color: 'var(--color-primary-dark)', fontSize: '14px' }}>
              {activePrediction?.model_name || 'XGBoost'}
            </div>
            <div className="model-metric-cell-sub">v{activePrediction?.model_version || '1.0.0'} · Joblib serialized</div>
          </div>

          <div className="model-metric-cell">
            <div className="model-metric-cell-label">Held-out test R² (offline)</div>
            <div className="model-metric-cell-value">0.9699</div>
            <div className="model-metric-cell-sub">XGBoost holdout — FAO-56 surrogate fidelity</div>
          </div>

          <div className="model-metric-cell">
            <div className="model-metric-cell-label">Test MAE</div>
            <div className="model-metric-cell-value">18.63 m³/day</div>
            <div className="model-metric-cell-sub">RMSE: 29.27 m³ · verified on holdout</div>
          </div>

          <div className="model-metric-cell">
            <div className="model-metric-cell-label">Feature space</div>
            <div className="model-metric-cell-value" style={{ color: 'var(--color-primary-dark)', fontSize: '14px' }}>
              22 features
            </div>
            <div className="model-metric-cell-sub">13 agronomic · 4 encoded · 5 interactions</div>
          </div>
        </div>

        <div className="model-benchmark-notice">
          <Info size={13} style={{ flexShrink: 0 }} />
          <span>
            <strong>Academic Transparency Notice:</strong> These metrics are static reference values from
            model training evaluated against formula-generated FAO-56 targets. They measure
            mathematical surrogate fidelity, not physical farm-gate water meter telemetry.
          </span>
        </div>
      </div>

      {/* Live Custom Farm Predictor */}
      <CustomFarmPredictor />

      {/* Scenario Simulation Section */}
      <div className="section-divider">
        <div className="section-divider-line" />
        <span className="section-divider-label">Scenario Simulation Records</span>
        <div className="section-divider-line" />
      </div>

      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '10px',
          marginBottom: '14px',
        }}
      >
        <div>
          <div className="subsection-heading">
            <Users size={18} />
            Synthetic Scenario Demonstration Data
          </div>
          <div className="subsection-subheading">
            Algorithmically generated farm profiles for multi-agent dispute mediation
            demonstration. These are not real farmer records.
          </div>
        </div>

        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <span className="provenance-pill simulated">SIMULATED DEMO RECORDS</span>
          <Link to="/scenario" className="btn btn-outline btn-sm">
            Configure Scenario
            <ArrowRight size={13} />
          </Link>
        </div>
      </div>

      {scenarioResult && predictions.length > 0 ? (
        <>
          {/* Scenario Predictions Table */}
          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">
                  Demonstration Farmers (n = {predictions.length})
                </div>
                <div className="card-subtitle">
                  Seed: {scenarioResult.scenario_id.slice(-4)} · Click a row to inspect
                  feature contributions
                </div>
              </div>
              <span className="provenance-pill simulated">Synthetic</span>
            </div>

            <div className="table-responsive">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Farmer ID</th>
                    <th className="numeric">Predicted Demand</th>
                    <th>Model</th>
                    <th>Crop</th>
                    <th>Growth Stage</th>
                    <th className="numeric">Farm Area</th>
                    <th className="numeric">Ref. ETo</th>
                    <th className="numeric">Kc</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {predictions.map((p) => {
                    const agent = farmers?.find(
                      (f) => (f as { farmer_id: string }).farmer_id === p.farmer_id
                    ) as Record<string, unknown> | undefined;
                    const isSelected = p.farmer_id === activeFarmerId;

                    return (
                      <tr
                        key={p.farmer_id || 'unknown'}
                        onClick={() => setSelectedFarmerId(p.farmer_id)}
                        style={{
                          cursor: 'pointer',
                          backgroundColor: isSelected ? '#f0fdf4' : 'inherit',
                        }}
                      >
                        <td style={{ fontFamily: 'monospace', fontWeight: isSelected ? 700 : 400 }}>
                          {p.farmer_id}
                        </td>
                        <td
                          className="numeric"
                          style={{ fontWeight: 700, color: 'var(--color-primary-dark)' }}
                        >
                          {formatWater(p.predicted_water_demand_m3)}
                        </td>
                        <td>
                          <Badge variant="neutral">{p.model_name}</Badge>
                        </td>
                        <td>{capitalize(String(agent?.crop || agent?.crop_type || p.input_summary?.crop_type || p.input_summary?.crop || '—'))}</td>
                        <td>{capitalize(String(agent?.growth_stage || p.input_summary?.growth_stage || '—'))}</td>
                        <td className="numeric">
                          {agent?.farm_area_hectares || p.input_summary?.farm_area_hectares
                            ? `${agent?.farm_area_hectares ?? p.input_summary?.farm_area_hectares} ha`
                            : '—'}
                        </td>
                        <td className="numeric">
                          {agent?.et0_mm_per_day || p.input_summary?.et0_mm_per_day
                            ? `${agent?.et0_mm_per_day ?? p.input_summary?.et0_mm_per_day} mm/d`
                            : '—'}
                        </td>
                        <td className="numeric">
                          {agent?.kc_value ?? p.input_summary?.kc_value ?? p.input_summary?.kc
                            ? String(agent?.kc_value ?? p.input_summary?.kc_value ?? p.input_summary?.kc)
                            : '—'}
                        </td>
                        <td>
                          <button
                            type="button"
                            className={`btn btn-sm ${isSelected ? 'btn-primary' : 'btn-outline'}`}
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelectedFarmerId(p.farmer_id);
                            }}
                          >
                            Inspect
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Selected Farmer: Feature Breakdown + Interval */}
          {activePrediction && (
            <div className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">
                    <TrendingUp size={16} />
                    Feature Contributions — {activeFarmerId}
                  </div>
                  <div
                    className="card-subtitle"
                    style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '6px' }}
                  >
                    <span>
                      Prediction:{' '}
                      <strong>{formatWater(activePrediction.predicted_water_demand_m3)}</strong>
                    </span>
                    <ConformalIntervalNote interval={activePrediction.conformal_interval} />
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                  {activeExplanation?.shap_available && (
                    <Badge variant="success">SHAP TreeExplainer</Badge>
                  )}
                  <span className="provenance-pill simulated">Simulated</span>
                </div>
              </div>

              <div className="shap-panel">
                {/* SHAP Chart */}
                <div>
                  {activeExplanation ? (
                    <ShapFeatureChart
                      contributors={
                        activeExplanation.top_contributors ||
                        activeExplanation.all_features ||
                        []
                      }
                      title="Dominant Agronomic Feature Contributions"
                    />
                  ) : (
                    <div
                      style={{
                        padding: '24px',
                        textAlign: 'center',
                        color: 'var(--text-subtle)',
                        fontSize: '13px',
                        background: '#f8fafc',
                        borderRadius: 'var(--radius-md)',
                        border: '1px dashed var(--border-default)',
                      }}
                    >
                      SHAP explanations unavailable for this record.
                    </div>
                  )}
                </div>

                {/* Context Panel */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div className="prediction-context-panel">
                    <div className="prediction-context-title">
                      <Info size={13} />
                      Prediction Summary
                    </div>
                    <p
                      style={{
                        fontSize: '13px',
                        color: 'var(--text-muted)',
                        lineHeight: '1.55',
                        margin: 0,
                      }}
                    >
                      {activeExplanation?.summary ||
                        `Demand for ${activeFarmerId} estimated using ${activePrediction.model_name} from FAO-56 Penman-Monteith crop evapotranspiration coefficients and soil water holding properties.`}
                    </p>
                  </div>

                  {activeFarmerAgent && (
                    <div className="prediction-context-panel" style={{ background: '#ffffff' }}>
                      <div className="prediction-context-title">Agent Parameters</div>
                      <div className="prediction-context-grid">
                        <div className="prediction-context-row">
                          <span className="prediction-context-key">Crop urgency</span>
                          <span className="prediction-context-val">
                            {Number(activeFarmerAgent.urgency ?? 0.5).toFixed(2)}
                          </span>
                        </div>
                        <div className="prediction-context-row">
                          <span className="prediction-context-key">Flexibility</span>
                          <span className="prediction-context-val">
                            {Number(activeFarmerAgent.flexibility ?? 0.5).toFixed(2)}
                          </span>
                        </div>
                        <div className="prediction-context-row">
                          <span className="prediction-context-key">Crop sensitivity (Ky)</span>
                          <span className="prediction-context-val">
                            {Number(activeFarmerAgent.crop_sensitivity ?? 1.0).toFixed(2)}
                          </span>
                        </div>
                        <div className="prediction-context-row">
                          <span className="prediction-context-key">Irrigation window</span>
                          <span className="prediction-context-val">
                            {String(activeFarmerAgent.preferred_start_hour ?? 6)}:00 +{' '}
                            {String(activeFarmerAgent.irrigation_window_hours ?? 4)}h
                          </span>
                        </div>
                      </div>
                    </div>
                  )}

                  <div className="academic-disclaimer">
                    <Info size={13} className="academic-disclaimer-icon" />
                    <span>
                      Feature contributions explain relative importance for this prediction.
                      They do not imply independent causality.
                    </span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* FAO-56 Agronomic Baseline Comparison */}
          {activePrediction && (
            <AgronomicComparisonCard
              prediction={activePrediction}
              farmerId={activeFarmerId}
            />
          )}
        </>
      ) : (
        <div
          className="card"
          style={{
            padding: '36px 24px',
            textAlign: 'center',
            background: '#f8fafc',
            border: '1px dashed var(--border-default)',
          }}
        >
          <h3
            style={{
              fontSize: '15px',
              fontWeight: 600,
              color: 'var(--color-primary-dark)',
              marginBottom: '8px',
            }}
          >
            No scenario loaded
          </h3>
          <p
            style={{
              color: 'var(--text-muted)',
              fontSize: '13px',
              maxWidth: '480px',
              margin: '0 auto 18px auto',
            }}
          >
            Run a custom farm prediction above at any time. To simulate multi-farmer water
            dispute mediation, LP optimization, and concessions, launch an academic scenario.
          </p>
          <Link
            to="/scenario"
            className="btn btn-outline btn-sm"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
          >
            Launch Scenario Simulation
            <ArrowRight size={14} />
          </Link>
        </div>
      )}
    </div>
  );
};
