import React from 'react';
import { AlertTriangle, AlertOctagon, ShieldAlert, CheckCircle2, Info } from 'lucide-react';
import { useScenario } from '../context/ScenarioContext';
import { EmptyState } from '../components/common/EmptyState';
import { MetricCard } from '../components/common/MetricCard';
import { ConflictListTable } from '../components/tables/ConflictListTable';
import { formatWater, formatPercent, capitalize } from '../utils/formatters';
import { Badge } from '../components/common/Badge';

type SeverityVariant = 'critical' | 'high' | 'medium' | 'low' | 'neutral';

function getSeverityVariant(sev: string): SeverityVariant {
  switch (sev.toLowerCase()) {
    case 'critical': return 'critical';
    case 'high':     return 'high';
    case 'medium':   return 'medium';
    case 'low':      return 'low';
    default:         return 'neutral';
  }
}

function getSeverityClass(sev: string): string {
  switch (sev.toLowerCase()) {
    case 'critical': return 'critical';
    case 'high':     return 'high';
    case 'medium':   return 'medium';
    default:         return 'low';
  }
}

export const ConflictsPage: React.FC = () => {
  const { scenarioResult } = useScenario();

  if (!scenarioResult) {
    return (
      <div>
        <div className="page-heading">
          <h1 className="page-title">Conflict Detection Engine</h1>
          <p className="page-description">
            Rule-based agrarian conflict detection across five distinct conflict topologies.
          </p>
        </div>
        <EmptyState />
      </div>
    );
  }

  const { conflicts, available_water_m3, total_demand_m3 } = scenarioResult;
  const conflictList = conflicts?.conflicts || [];
  const totalConflicts = conflicts?.total_conflicts ?? 0;
  const highestSeverity = conflicts?.highest_severity || 'none';
  const resourceGap = conflicts?.resource_gap_m3 ?? 0;
  const shortageRatio = conflicts?.overall_shortage_ratio ?? 0;

  return (
    <div>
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
            <h1 className="page-title">Conflict Detection Engine</h1>
            <p className="page-description">
              Rule-based detector evaluates resource scarcity, canal delivery bottlenecks,
              overlapping irrigation schedules, and farmer priority tensions.
            </p>
          </div>
          <span className="provenance-pill simulated">Simulated scenario</span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="kpi-grid">
        <MetricCard
          label="Conflicts Detected"
          value={totalConflicts}
          unit={totalConflicts === 1 ? 'dispute' : 'disputes'}
          footnote="Triggering automated mediation"
          icon={<AlertTriangle size={18} />}
        />
        <MetricCard
          label="Highest Severity"
          value={capitalize(highestSeverity)}
          footnote="Determines urgency weighting"
          icon={<AlertOctagon size={18} />}
        />
        <MetricCard
          label="Resource Gap"
          value={formatWater(resourceGap)}
          footnote={`Shortage ratio: ${formatPercent(shortageRatio)}`}
          icon={<ShieldAlert size={18} />}
        />
        <MetricCard
          label="Supply vs Demand"
          value={formatWater(available_water_m3)}
          footnote={`Demand: ${formatWater(total_demand_m3)}`}
        />
      </div>

      {/* Zero conflicts state */}
      {totalConflicts === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: '48px 24px' }}>
          <CheckCircle2
            size={40}
            style={{ color: 'var(--status-success)', margin: '0 auto 12px auto' }}
          />
          <h3
            style={{
              fontSize: '16px',
              fontWeight: 600,
              color: 'var(--color-primary-dark)',
              marginBottom: '8px',
            }}
          >
            No conflicts detected
          </h3>
          <p
            style={{
              color: 'var(--text-muted)',
              fontSize: '13px',
              maxWidth: '440px',
              margin: '0 auto',
            }}
          >
            Canal supply ({formatWater(available_water_m3)}) covers aggregate demand (
            {formatWater(total_demand_m3)}). No allocation rationing or concession rounds
            required.
          </p>
        </div>
      ) : (
        <>
          {/* Conflict cards */}
          <div style={{ marginBottom: '20px' }}>
            {conflictList.map((c) => {
              const sevClass = getSeverityClass(c.severity);
              return (
                <div key={c.conflict_id} className="conflict-card">
                  <div className={`conflict-card-stripe ${sevClass}`} />

                  <div className="conflict-card-body">
                    <div className="conflict-card-header">
                      <div>
                        <div className="conflict-card-type">
                          {c.conflict_type.replace(/_/g, ' ')}
                        </div>
                        <div className="conflict-card-id">{c.conflict_id}</div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <Badge variant={getSeverityVariant(c.severity)}>
                          {c.severity.toUpperCase()} · {c.severity_score.toFixed(2)}
                        </Badge>
                        <div className="conflict-card-gap">
                          <div className="conflict-card-gap-label">Resource deficit</div>
                          <div className="conflict-card-gap-value">
                            {formatWater(c.resource_gap_m3)}
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="conflict-card-meta">
                      <div>
                        <div className="conflict-meta-item-label">Affected farmers</div>
                        <div className="conflict-farmer-tags">
                          {c.involved_farmer_ids.map((id) => (
                            <span key={id} className="conflict-farmer-tag">
                              {id}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div>
                        <div className="conflict-meta-item-label">Water envelope</div>
                        <div style={{ fontSize: '12px', color: 'var(--text-main)', marginTop: '4px' }}>
                          Demand: <strong>{formatWater(c.total_demand_m3)}</strong>
                          {' · '}
                          Available: <strong>{formatWater(c.available_water_m3)}</strong>
                        </div>
                      </div>
                    </div>

                    <div>
                      <div className="conflict-rationale-label">Detection rationale</div>
                      <p className="conflict-rationale">{c.explanation}</p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Conflict table */}
          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">All Conflict Records</div>
                <div className="card-subtitle">
                  Tabular view — sortable for export or audit
                </div>
              </div>
              <Badge variant="neutral">{conflictList.length} records</Badge>
            </div>
            <ConflictListTable conflicts={conflictList} />
          </div>
        </>
      )}

      <div className="academic-disclaimer">
        <Info size={14} className="academic-disclaimer-icon" />
        <span>
          <strong>Simulation note:</strong> Conflicts are detected from algorithmically
          generated farmer demand profiles. Conflict types, severities, and farmer IDs are
          simulation artefacts — not records of real disputes.
        </span>
      </div>
    </div>
  );
};
