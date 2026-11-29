import React from 'react';
import { Scale, CheckCircle, AlertTriangle, ShieldCheck, Clock, Info } from 'lucide-react';
import { useScenario } from '../context/ScenarioContext';
import { EmptyState } from '../components/common/EmptyState';
import { MetricCard } from '../components/common/MetricCard';
import { FarmerAllocationTable } from '../components/tables/FarmerAllocationTable';
import { DemandAllocationChart } from '../components/charts/DemandAllocationChart';
import { SatisfactionBarChart } from '../components/charts/SatisfactionBarChart';
import { formatWater, formatPercent, capitalize } from '../utils/formatters';
import { Badge } from '../components/common/Badge';

export const AllocationPage: React.FC = () => {
  const { scenarioResult } = useScenario();

  if (!scenarioResult) {
    return (
      <div>
        <div className="page-heading">
          <h1 className="page-title">Water Allocation Optimization</h1>
          <p className="page-description">
            Google OR-Tools GLOP linear programming enforces physical conservation
            constraints, survival minimums, and weighted satisfaction maximization.
          </p>
        </div>
        <EmptyState />
      </div>
    );
  }

  const { initial_allocation, available_water_m3, total_demand_m3 } = scenarioResult;
  const {
    solver_status,
    allocation_method,
    total_allocated_m3,
    total_unmet_demand_m3,
    remaining_water_m3,
    utilization,
    fairness_score,
    average_satisfaction,
    solver_wall_time_ms,
    verification,
    allocations,
  } = initial_allocation;

  const isScarcity = (total_demand_m3 ?? 0) > available_water_m3;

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
            <h1 className="page-title">Water Allocation Optimization</h1>
            <p className="page-description">
              OR-Tools GLOP linear program enforces conservation (H1), non-negativity (H2),
              and demand bounds (H3). Results are independently verified before display.
            </p>
          </div>
          <span className="provenance-pill simulated">Simulated scenario</span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="kpi-grid">
        <MetricCard
          label="Allocation Method"
          value={allocation_method}
          footnote={`Solver: ${capitalize(solver_status)}`}
          icon={<Scale size={18} />}
        />
        <MetricCard
          label="Total Allocated"
          value={formatWater(total_allocated_m3)}
          footnote={`Supply: ${formatWater(available_water_m3)} · ${formatPercent(utilization)} utilised`}
          icon={<CheckCircle size={18} />}
        />
        <MetricCard
          label="Unmet Demand"
          value={formatWater(total_unmet_demand_m3)}
          footnote={`Total demand: ${formatWater(total_demand_m3)}`}
          icon={<AlertTriangle size={18} />}
        />
        <MetricCard
          label="Jain's Fairness Index"
          value={fairness_score.toFixed(4)}
          footnote={`Avg satisfaction: ${formatPercent(average_satisfaction)}`}
          icon={<ShieldCheck size={18} />}
        />
      </div>

      {/* Scarcity context banner */}
      {isScarcity && (
        <div
          className="alert alert-warning"
          style={{ marginBottom: '20px' }}
        >
          <AlertTriangle size={16} style={{ flexShrink: 0 }} />
          <div>
            <strong>Scarcity scenario:</strong> Aggregate demand ({formatWater(total_demand_m3)})
            exceeds available supply ({formatWater(available_water_m3)}). The LP solver has
            distributed shortfall proportionally subject to survival floor constraints.
          </div>
        </div>
      )}

      {/* Constraint Verification */}
      <div className="card" style={{ padding: '16px 20px', background: '#f8fafc' }}>
        <div className="card-header" style={{ marginBottom: '14px', paddingBottom: '10px' }}>
          <div>
            <div className="card-title" style={{ fontSize: '14px' }}>
              <ShieldCheck size={16} style={{ color: 'var(--color-primary)' }} />
              Independent Mathematical Constraint Verification
            </div>
            <div className="card-subtitle">
              Verified by an independent post-solve checker before the outcome is presented.
              Constraints are physical invariants, not business rules.
            </div>
          </div>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '12px',
              color: 'var(--text-subtle)',
            }}
          >
            <Clock size={13} />
            <span>
              Solver time:{' '}
              {solver_wall_time_ms ? `${solver_wall_time_ms.toFixed(2)} ms` : '—'}
            </span>
          </div>
        </div>

        <div className="constraint-grid">
          <div className="constraint-cell">
            <div className="constraint-cell-label">H1 — Water conservation</div>
            <span
              className={`constraint-status ${verification.total_water_ok ? 'verified' : 'violation'}`}
            >
              {verification.total_water_ok ? (
                <>
                  <CheckCircle size={12} />
                  Verified
                </>
              ) : (
                <>
                  <AlertTriangle size={12} />
                  Violation
                </>
              )}
            </span>
            <div className="constraint-cell-formula">∑ xᵢ ≤ W</div>
          </div>

          <div className="constraint-cell">
            <div className="constraint-cell-label">H2 — Non-negativity</div>
            <span
              className={`constraint-status ${verification.non_negative_ok ? 'verified' : 'violation'}`}
            >
              {verification.non_negative_ok ? (
                <>
                  <CheckCircle size={12} />
                  Verified
                </>
              ) : (
                <>
                  <AlertTriangle size={12} />
                  Violation
                </>
              )}
            </span>
            <div className="constraint-cell-formula">xᵢ ≥ 0</div>
          </div>

          <div className="constraint-cell">
            <div className="constraint-cell-label">H3 — Maximum bound</div>
            <span
              className={`constraint-status ${verification.maximum_ok ? 'verified' : 'violation'}`}
            >
              {verification.maximum_ok ? (
                <>
                  <CheckCircle size={12} />
                  Verified
                </>
              ) : (
                <>
                  <AlertTriangle size={12} />
                  Violation
                </>
              )}
            </span>
            <div className="constraint-cell-formula">xᵢ ≤ maxᵢ</div>
          </div>

          <div className="constraint-cell">
            <div className="constraint-cell-label">Numerical stability</div>
            <span
              className={`constraint-status ${verification.no_nan_ok ? 'verified' : 'violation'}`}
            >
              {verification.no_nan_ok ? (
                <>
                  <CheckCircle size={12} />
                  No NaN / Inf
                </>
              ) : (
                <>
                  <AlertTriangle size={12} />
                  Numerical error
                </>
              )}
            </span>
            <div className="constraint-cell-formula">All values finite</div>
          </div>
        </div>

        {verification.violations.length > 0 && (
          <div className="alert alert-error" style={{ marginTop: '12px', marginBottom: 0 }}>
            <AlertTriangle size={16} />
            <div>Violations detected: {verification.violations.join(', ')}</div>
          </div>
        )}
      </div>

      {/* Charts */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(440px, 1fr))',
          gap: '20px',
          marginBottom: '20px',
        }}
      >
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Demand vs Allocation</div>
              <div className="card-subtitle">
                Volumetric distribution per farmer agent (m³)
              </div>
            </div>
          </div>
          <DemandAllocationChart allocations={allocations} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Satisfaction Distribution</div>
              <div className="card-subtitle">
                Ratio of allocated to predicted demand.{' '}
                <strong>Jain's Index: {fairness_score.toFixed(3)}</strong>
              </div>
            </div>
          </div>
          <SatisfactionBarChart allocations={allocations} />
        </div>
      </div>

      {/* Allocation Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Farmer-Wise Allocation Schedule</div>
            <div className="card-subtitle">
              Remaining unallocated supply:{' '}
              <strong>{formatWater(remaining_water_m3)}</strong>
            </div>
          </div>
          <Badge variant="neutral">{allocations.length} Farmers</Badge>
        </div>
        <FarmerAllocationTable allocations={allocations} />
      </div>

      {/* Disclaimer */}
      <div className="academic-disclaimer">
        <Info size={14} className="academic-disclaimer-icon" />
        <span>
          <strong>Methodology note:</strong> Water demands are estimated using XGBoost (trained
          on FAO-56 synthetic targets). Allocations are computed by OR-Tools GLOP. All figures
          represent simulated mediation results, not real canal command area deliveries.
        </span>
      </div>
    </div>
  );
};
