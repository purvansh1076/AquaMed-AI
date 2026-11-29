/**
 * AquaMedi AI — Water Allocation Report
 * =====================================
 * Formal administrative report for reviewing and exporting water allocation
 * and mediation outcomes. For academic and decision-support use only —
 * not a legally binding instrument.
 */

import React from 'react';
import { Download, Printer, CheckCircle2, Info } from 'lucide-react';
import { useScenario } from '../context/ScenarioContext';
import { formatWater, formatPercent, capitalize } from '../utils/formatters';

export const ReportsPage: React.FC = () => {
  const { scenarioResult } = useScenario();

  const handlePrint = () => {
    window.print();
  };

  const handleExportCSV = () => {
    const allocations = scenarioResult?.initial_allocation?.allocations || [];
    if (allocations.length === 0) {
      alert('No scenario allocations available to export. Run a scenario first.');
      return;
    }

    const headers = [
      'Farmer ID',
      'Crop Type',
      'Growth Stage',
      'Requested Demand (m3)',
      'Allocated Water (m3)',
      'Satisfaction (%)',
      'Floor Status',
    ];

    const rows = allocations.map((a) => [
      a.farmer_id,
      a.crop,
      a.growth_stage,
      a.predicted_demand_m3.toFixed(1),
      a.allocated_water_m3.toFixed(1),
      (a.satisfaction_ratio * 100).toFixed(1),
      a.allocated_water_m3 >= a.minimum_requirement_m3 ? 'Floor Met' : 'Survival Deficit',
    ]);

    const csvContent =
      'data:text/csv;charset=utf-8,' +
      [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute(
      'download',
      `aqua_medi_report_${scenarioResult?.scenario_id || 'sample'}.csv`
    );
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div style={{ maxWidth: '1000px', margin: '0 auto', paddingBottom: '40px' }}>
      {/* Page header */}
      <div className="page-heading">
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-start',
            gap: '12px',
            flexWrap: 'wrap',
          }}
        >
          <div>
            <h1 className="page-title">Water Allocation Report</h1>
            <p className="page-description">
              Administrative record of simulated water allocation and dispute mediation outcome.
              For academic review and decision-support only.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '8px', flexShrink: 0 }} className="no-print">
            <button
              type="button"
              onClick={handleExportCSV}
              className="btn btn-outline btn-sm"
            >
              <Download size={14} />
              Export CSV
            </button>
            <button
              type="button"
              onClick={handlePrint}
              className="btn btn-primary btn-sm"
              style={{ backgroundColor: '#12315B', borderColor: '#12315B' }}
            >
              <Printer size={14} />
              Print Report
            </button>
          </div>
        </div>
      </div>

      {/* Demonstration data notice */}
      <div className="academic-disclaimer" style={{ marginBottom: '20px' }}>
        <Info size={14} className="academic-disclaimer-icon" />
        <span>
          <strong>Academic demonstration:</strong> All allocation figures below are computed
          from synthetically generated farmer demand profiles. This document is produced by an
          academic multi-agent simulation system and does not constitute a legally binding water
          order or government record.
        </span>
      </div>

      {/* Executive Summary */}
      <div
        style={{
          backgroundColor: '#FFFFFF',
          border: '1px solid var(--border-default)',
          marginBottom: '20px',
        }}
      >
        <div
          style={{
            padding: '14px 18px',
            backgroundColor: '#F5F7F9',
            borderBottom: '1px solid var(--border-default)',
          }}
        >
          <h2
            style={{
              fontSize: '13px',
              fontWeight: 700,
              color: '#12315B',
              textTransform: 'uppercase',
              letterSpacing: '0.4px',
              margin: 0,
            }}
          >
            Executive Summary
          </h2>
        </div>

        <div
          style={{
            padding: '20px',
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
            gap: '16px',
          }}
        >
          <div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>
              Scenario ID
            </div>
            <div
              style={{
                fontSize: '14px',
                fontWeight: 700,
                color: '#12315B',
                marginTop: '2px',
                fontFamily: 'monospace',
              }}
            >
              {scenarioResult?.scenario_id || 'No scenario loaded'}
            </div>
          </div>

          <div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>
              Canal Supply
            </div>
            <div style={{ fontSize: '14px', fontWeight: 700, color: '#263445', marginTop: '2px' }}>
              {formatWater(scenarioResult?.available_water_m3 ?? 0)}
            </div>
          </div>

          <div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>
              Aggregate Demand
            </div>
            <div style={{ fontSize: '14px', fontWeight: 700, color: '#263445', marginTop: '2px' }}>
              {formatWater(scenarioResult?.total_demand_m3 ?? 0)}
            </div>
          </div>

          <div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>
              Allocation Method
            </div>
            <div style={{ fontSize: '14px', fontWeight: 700, color: '#12315B', marginTop: '2px' }}>
              {capitalize(
                scenarioResult?.initial_allocation?.allocation_method || 'GLOP Linear Programming'
              )}
            </div>
          </div>

          <div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>
              Jain's Fairness Index
            </div>
            <div style={{ fontSize: '14px', fontWeight: 700, color: '#176B45', marginTop: '2px' }}>
              {scenarioResult?.final_decision?.fairness_score?.toFixed(4) || '—'}
            </div>
          </div>

          <div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>
              Mediation Outcome
            </div>
            <div style={{ fontSize: '14px', fontWeight: 700, color: '#176B45', marginTop: '2px' }}>
              {capitalize(
                scenarioResult?.negotiation?.agreement_status || 'Not available'
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Allocation Table */}
      <div
        style={{
          backgroundColor: '#FFFFFF',
          border: '1px solid var(--border-default)',
          marginBottom: '20px',
        }}
      >
        <div
          style={{
            padding: '14px 18px',
            backgroundColor: '#F5F7F9',
            borderBottom: '1px solid var(--border-default)',
          }}
        >
          <h3
            style={{
              fontSize: '13px',
              fontWeight: 700,
              color: '#12315B',
              margin: 0,
            }}
          >
            Farmer Allocation Schedule
          </h3>
        </div>

        <div className="table-responsive">
          <table className="gov-data-table" aria-label="Official Allocation Schedule">
            <thead>
              <tr>
                <th>Farmer ID</th>
                <th>Crop Type</th>
                <th>Growth Stage</th>
                <th style={{ textAlign: 'right' }}>Requested (m³)</th>
                <th style={{ textAlign: 'right' }}>Allocated (m³)</th>
                <th style={{ textAlign: 'right' }}>Fulfilment</th>
                <th>Floor Status</th>
              </tr>
            </thead>
            <tbody>
              {(scenarioResult?.initial_allocation?.allocations || []).length > 0 ? (
                scenarioResult!.initial_allocation!.allocations.map((a) => (
                  <tr key={a.farmer_id}>
                    <td style={{ fontWeight: 600, color: '#12315B', fontFamily: 'monospace' }}>
                      {a.farmer_id}
                    </td>
                    <td>{capitalize(a.crop)}</td>
                    <td>{capitalize(a.growth_stage)}</td>
                    <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                      {formatWater(a.predicted_demand_m3)}
                    </td>
                    <td
                      style={{
                        textAlign: 'right',
                        fontWeight: 600,
                        color: '#176B45',
                        fontVariantNumeric: 'tabular-nums',
                      }}
                    >
                      {formatWater(a.allocated_water_m3)}
                    </td>
                    <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                      {formatPercent(a.satisfaction_ratio)}
                    </td>
                    <td>
                      {a.allocated_water_m3 >= a.minimum_requirement_m3 ? (
                        <span className="status-badge-adequate">
                          <CheckCircle2 size={11} />
                          Floor met
                        </span>
                      ) : (
                        <span className="status-badge-shortage">Survival deficit</span>
                      )}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td
                    colSpan={7}
                    style={{
                      textAlign: 'center',
                      padding: '28px',
                      color: 'var(--text-muted)',
                    }}
                  >
                    No scenario loaded. Run a scenario to generate allocation records.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Footer */}
      <div
        style={{
          backgroundColor: '#FFFFFF',
          border: '1px solid var(--border-default)',
          borderLeft: '4px solid #176B45',
          padding: '12px 16px',
          fontSize: '12px',
          color: 'var(--text-muted)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '8px',
        }}
      >
        <div>
          <strong style={{ color: '#12315B' }}>AquaMedi AI</strong> — Academic Decision-Support
          System. Allocations computed by OR-Tools GLOP + FAO-56. Simulation data only.
        </div>
        <div>
          Generated: <strong>{new Date().toLocaleDateString('en-IN')}</strong>
        </div>
      </div>
    </div>
  );
};
