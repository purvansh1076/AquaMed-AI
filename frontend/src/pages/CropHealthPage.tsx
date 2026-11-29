/**
 * AquaMedi AI — Crop Health & Moisture Stress Diagnostics
 * ========================================================
 * Demonstrates FAO-56 water depletion diagnostics on a set of
 * representative crop plots. Data is static demonstration content —
 * not telemetry from real farm sensors.
 */

import React, { useState } from 'react';
import { AlertTriangle, CheckCircle2, AlertOctagon, Info } from 'lucide-react';
import { MetricCard } from '../components/common/MetricCard';

interface CropHealthRecord {
  plot_id: string;
  farmer_name: string;
  crop: string;
  stage: string;
  soil_type: string;
  stress_index: number;
  moisture_pct: number;
  status: 'Optimal' | 'Moderate Stress' | 'Critical Stress';
  recommended_action: string;
}

/** Static demonstration records — not from real sensors or farm telemetry */
const SAMPLE_HEALTH_RECORDS: CropHealthRecord[] = [
  {
    plot_id: 'PLOT-01',
    farmer_name: 'Ramesh Patil',
    crop: 'Sugarcane',
    stage: 'Grand Growth',
    soil_type: 'Black Vertisol',
    stress_index: 0.18,
    moisture_pct: 68,
    status: 'Optimal',
    recommended_action: 'Maintain standard 10-day furrow irrigation cycle.',
  },
  {
    plot_id: 'PLOT-02',
    farmer_name: 'Suresh Deshmukh',
    crop: 'Cotton',
    stage: 'Boll Development',
    soil_type: 'Medium Black',
    stress_index: 0.42,
    moisture_pct: 46,
    status: 'Moderate Stress',
    recommended_action: 'Schedule 35 mm irrigation within next 48 hours.',
  },
  {
    plot_id: 'PLOT-03',
    farmer_name: 'Anand Shinde',
    crop: 'Soybean',
    stage: 'Pod Initiation',
    soil_type: 'Clay Loam',
    stress_index: 0.76,
    moisture_pct: 28,
    status: 'Critical Stress',
    recommended_action: 'Priority water release needed to prevent pod drop.',
  },
  {
    plot_id: 'PLOT-04',
    farmer_name: 'Kishor Kale',
    crop: 'Wheat',
    stage: 'Crown Root',
    soil_type: 'Sandy Loam',
    stress_index: 0.35,
    moisture_pct: 52,
    status: 'Moderate Stress',
    recommended_action: 'Light irrigation recommended within 3 days.',
  },
  {
    plot_id: 'PLOT-05',
    farmer_name: 'Sunil Jadhav',
    crop: 'Maize',
    stage: 'Tasseling',
    soil_type: 'Clay Loam',
    stress_index: 0.82,
    moisture_pct: 22,
    status: 'Critical Stress',
    recommended_action: 'Water stress during pollination will cause severe yield loss. Urgent supply required.',
  },
  {
    plot_id: 'PLOT-06',
    farmer_name: 'Vikas More',
    crop: 'Groundnut',
    stage: 'Pegging',
    soil_type: 'Sandy Loam',
    stress_index: 0.25,
    moisture_pct: 62,
    status: 'Optimal',
    recommended_action: 'Soil moisture adequate for peg penetration.',
  },
];

function getStressClass(status: string): 'optimal' | 'moderate' | 'critical' {
  if (status === 'Optimal') return 'optimal';
  if (status === 'Moderate Stress') return 'moderate';
  return 'critical';
}

export const CropHealthPage: React.FC = () => {
  const [filterStatus, setFilterStatus] = useState<string>('all');

  const filtered = SAMPLE_HEALTH_RECORDS.filter((r) =>
    filterStatus === 'all' ? true : r.status === filterStatus
  );

  const optimalCount = SAMPLE_HEALTH_RECORDS.filter((r) => r.status === 'Optimal').length;
  const moderateCount = SAMPLE_HEALTH_RECORDS.filter((r) => r.status === 'Moderate Stress').length;
  const criticalCount = SAMPLE_HEALTH_RECORDS.filter((r) => r.status === 'Critical Stress').length;

  return (
    <div>
      {/* Page Heading */}
      <div className="page-heading">
        <div
          style={{
            display: 'flex',
            alignItems: 'flex-start',
            justifyContent: 'space-between',
            gap: '12px',
            flexWrap: 'wrap',
          }}
        >
          <div>
            <h1 className="page-title">Crop Health &amp; Moisture Stress Diagnostics</h1>
            <p className="page-description">
              FAO-56 water depletion diagnostics for canal command area plots. Stress indices
              derived from root-zone depletion relative to readily available water (RAW).
            </p>
          </div>
          <span className="provenance-pill demo-data">Static demonstration data</span>
        </div>
      </div>

      {/* Demo data notice */}
      <div className="academic-disclaimer" style={{ marginBottom: '20px' }}>
        <Info size={14} className="academic-disclaimer-icon" />
        <span>
          <strong>Demonstration content:</strong> The plots below are static representative
          records illustrating FAO-56 stress diagnostics and canal rotation priority logic.
          They are not real sensor readings or farm telemetry. A production deployment would
          ingest live soil moisture and weather data from field sensors.
        </span>
      </div>

      {/* KPI summary */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '14px',
          marginBottom: '20px',
        }}
      >
        <MetricCard
          label="Optimal Moisture Plots"
          value={optimalCount}
          unit="plots"
          footnote="Soil moisture > 60% field capacity"
          icon={<CheckCircle2 size={18} style={{ color: '#176B45' }} />}
        />
        <MetricCard
          label="Moderate Stress Plots"
          value={moderateCount}
          unit="plots"
          footnote="Irrigation due within 48–72 hours"
          icon={<AlertTriangle size={18} style={{ color: '#C58B20' }} />}
        />
        <MetricCard
          label="Critical Stress Plots"
          value={criticalCount}
          unit="plots"
          footnote="Yield loss risk — high priority release"
          icon={<AlertOctagon size={18} style={{ color: '#B42318' }} />}
        />
      </div>

      {/* Diagnostics Table */}
      <div className="card" style={{ padding: 0 }}>
        <div
          style={{
            padding: '12px 18px',
            backgroundColor: '#F5F7F9',
            borderBottom: '1px solid var(--border-default)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: '12px',
            flexWrap: 'wrap',
          }}
        >
          <div style={{ fontSize: '13px', fontWeight: 700, color: '#12315B' }}>
            Plot-Wise Moisture &amp; Stress Registry
          </div>

          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="form-control"
            style={{ width: 'auto', fontSize: '12px', padding: '4px 8px' }}
            aria-label="Filter by stress status"
          >
            <option value="all">All statuses</option>
            <option value="Optimal">Optimal</option>
            <option value="Moderate Stress">Moderate Stress</option>
            <option value="Critical Stress">Critical Stress</option>
          </select>
        </div>

        <div className="table-responsive">
          <table className="gov-data-table" aria-label="Crop Health Diagnostics Table">
            <thead>
              <tr>
                <th>Plot ID</th>
                <th>Farmer</th>
                <th>Crop</th>
                <th>Growth Stage</th>
                <th>Soil Type</th>
                <th style={{ textAlign: 'right' }}>Moisture</th>
                <th style={{ textAlign: 'right' }}>Stress Index</th>
                <th></th>
                <th>Diagnostic Status</th>
                <th>Recommended Action</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => {
                const cls = getStressClass(r.status);
                return (
                  <tr key={r.plot_id}>
                    <td style={{ fontWeight: 700, color: '#12315B', fontFamily: 'monospace' }}>
                      {r.plot_id}
                    </td>
                    <td style={{ fontWeight: 500 }}>{r.farmer_name}</td>
                    <td>{r.crop}</td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{r.stage}</td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{r.soil_type}</td>
                    <td
                      style={{
                        textAlign: 'right',
                        fontWeight: 600,
                        fontVariantNumeric: 'tabular-nums',
                      }}
                    >
                      {r.moisture_pct}%
                    </td>
                    <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                      {r.stress_index.toFixed(2)}
                    </td>
                    <td style={{ padding: '10px 6px' }}>
                      {/* Visual stress bar */}
                      <div className="stress-bar-wrapper">
                        <div className="stress-bar-bg">
                          <div
                            className={`stress-bar-fill ${cls}`}
                            style={{ width: `${r.stress_index * 100}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td>
                      {r.status === 'Optimal' && (
                        <span className="status-badge-adequate">
                          <CheckCircle2 size={11} />
                          Optimal
                        </span>
                      )}
                      {r.status === 'Moderate Stress' && (
                        <span className="status-badge-partial">
                          <AlertTriangle size={11} />
                          Moderate
                        </span>
                      )}
                      {r.status === 'Critical Stress' && (
                        <span className="status-badge-shortage">
                          <AlertOctagon size={11} />
                          Critical
                        </span>
                      )}
                    </td>
                    <td style={{ fontSize: '12px', color: 'var(--text-main)', lineHeight: '1.4' }}>
                      {r.recommended_action}
                    </td>
                  </tr>
                );
              })}

              {filtered.length === 0 && (
                <tr>
                  <td
                    colSpan={10}
                    style={{ textAlign: 'center', padding: '24px', color: 'var(--text-subtle)' }}
                  >
                    No records match the selected filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Methodology note */}
      <div className="academic-disclaimer" style={{ marginTop: '16px' }}>
        <Info size={14} className="academic-disclaimer-icon" />
        <span>
          <strong>Methodology:</strong> Stress indices are computed from FAO-56 root-zone
          depletion (Dr &gt; RAW). RAW = p × TAW, where p is the crop depletion fraction and
          TAW is total available water based on root depth and soil texture. Diagnostic advice
          supports canal rotation priority scheduling.
        </span>
      </div>
    </div>
  );
};
