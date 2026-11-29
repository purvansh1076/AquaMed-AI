import React from 'react';
import { Handshake, GitCommit, ShieldAlert, TrendingUp, Info } from 'lucide-react';
import { useScenario } from '../context/ScenarioContext';
import { EmptyState } from '../components/common/EmptyState';
import { MetricCard } from '../components/common/MetricCard';
import { ConcessionTable } from '../components/tables/ConcessionTable';
import { FairnessTrajectoryChart } from '../components/charts/FairnessTrajectoryChart';
import { capitalize } from '../utils/formatters';
import { Badge } from '../components/common/Badge';

export const NegotiationPage: React.FC = () => {
  const { scenarioResult } = useScenario();

  if (!scenarioResult) {
    return (
      <div>
        <div className="page-heading">
          <h1 className="page-title">Multi-Agent Negotiation</h1>
          <p className="page-description">
            Nash-bargaining-inspired iterative dispute mediation protocol between autonomous
            digital twin farmer agents.
          </p>
        </div>
        <EmptyState />
      </div>
    );
  }

  const { negotiation, explanations } = scenarioResult;
  const agreement = negotiation?.agreement;
  const rounds = negotiation?.rounds || [];
  const concessions = agreement?.concessions || [];
  const status =
    agreement?.agreement_status || negotiation?.agreement_status || scenarioResult.status;
  const terminationReason =
    agreement?.termination_reason ||
    negotiation?.termination_reason ||
    'Initial allocation accepted.';

  const fairnessHistory = agreement?.round_fairness_history || [];
  const nashHistory = agreement?.round_nash_history || [];
  const batnaExplanations = explanations?.negotiation_explanation?.batna_explanations || [];

  const statusIsAgreed = status === 'agreed' || status === 'AGREEMENT_REACHED';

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
            <h1 className="page-title">Multi-Agent Negotiation</h1>
            <p className="page-description">
              Autonomous digital twins evaluate utility functions, protect BATNA floors, offer
              concessions, and reach verifiable consensus using a Nash-inspired bargaining
              objective.
            </p>
          </div>
          <span className="provenance-pill simulated">Simulated scenario</span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="kpi-grid">
        <MetricCard
          label="Negotiation Outcome"
          value={capitalize(status.replace(/_/g, ' '))}
          footnote={`Status: ${status.toUpperCase()}`}
          icon={<Handshake size={18} />}
        />
        <MetricCard
          label="Negotiation Rounds"
          value={agreement?.negotiation_rounds ?? (negotiation?.n_rounds ?? 1)}
          unit="rounds"
          footnote="Bounded by max_rounds = 5"
          icon={<GitCommit size={18} />}
        />
        <MetricCard
          label="Concessions Recorded"
          value={concessions.length}
          unit="actions"
          footnote="Flexibility and urgency-scaled reductions"
          icon={<TrendingUp size={18} />}
        />
        <MetricCard
          label="BATNA Protection"
          value="Enforced"
          footnote="Survival floor guaranteed for all agents"
          icon={<ShieldAlert size={18} />}
        />
      </div>

      {/* Outcome Banner */}
      <div
        className="card"
        style={{
          padding: '14px 18px',
          background: statusIsAgreed
            ? 'var(--status-success-bg)'
            : 'var(--status-warning-bg)',
          borderLeft: `4px solid ${statusIsAgreed ? 'var(--status-success)' : 'var(--status-warning)'}`,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          <Badge variant={statusIsAgreed ? 'success' : 'warning'}>
            {status.replace(/_/g, ' ').toUpperCase()}
          </Badge>
          <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-main)' }}>
            {terminationReason}
          </span>
        </div>
        {explanations?.negotiation_explanation?.summary && (
          <p style={{ marginTop: '8px', fontSize: '13px', color: 'var(--text-muted)', margin: '8px 0 0 0' }}>
            {explanations.negotiation_explanation.summary}
          </p>
        )}
      </div>

      {/* Round Timeline */}
      {rounds.length > 0 && (
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Negotiation Rounds — Audit Trail</div>
              <div className="card-subtitle">
                Farmer response counts, Nash objective, and LP re-optimisation per round
              </div>
            </div>
            <Badge variant="neutral">{rounds.length} round{rounds.length !== 1 ? 's' : ''}</Badge>
          </div>

          <div className="negotiation-timeline">
            {rounds.map((r) => (
              <div key={r.round_number} className="negotiation-round-row">
                <div className="negotiation-round-marker">
                  <div className="negotiation-round-bubble">{r.round_number}</div>
                </div>

                <div className="negotiation-round-body">
                  <div className="negotiation-round-header">
                    <div className="negotiation-round-title">Round {r.round_number}</div>
                    {r.nash_objective !== undefined && (
                      <div
                        style={{
                          fontSize: '11px',
                          color: 'var(--text-subtle)',
                          fontFamily: 'monospace',
                        }}
                      >
                        Nash obj: {Number(r.nash_objective).toFixed(4)}
                      </div>
                    )}
                  </div>

                  <div className="negotiation-round-stats">
                    {r.n_accepting !== undefined && (
                      <div className="negotiation-stat">
                        <div className="negotiation-stat-label">Accepted</div>
                        <div className="negotiation-stat-value accepted">
                          {r.n_accepting}
                        </div>
                      </div>
                    )}
                    {r.n_requesting_change !== undefined && (
                      <div className="negotiation-stat">
                        <div className="negotiation-stat-label">Requested change</div>
                        <div className="negotiation-stat-value requested">
                          {r.n_requesting_change}
                        </div>
                      </div>
                    )}
                    {r.n_rejecting !== undefined && (
                      <div className="negotiation-stat">
                        <div className="negotiation-stat-label">Rejected</div>
                        <div className="negotiation-stat-value rejected">{r.n_rejecting}</div>
                      </div>
                    )}
                    {r.fairness_score !== undefined && (
                      <div className="negotiation-stat">
                        <div className="negotiation-stat-label">Jain's fairness</div>
                        <div className="negotiation-stat-value">
                          {Number(r.fairness_score).toFixed(3)}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Fairness Trajectory Chart */}
      {fairnessHistory.length > 0 && (
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Fairness Trajectory Over Rounds</div>
              <div className="card-subtitle">
                Jain's Fairness Index progression — higher is better (max 1.0)
              </div>
            </div>
          </div>
          <div className="fairness-chart-wrap">
            <FairnessTrajectoryChart fairnessHistory={fairnessHistory} nashHistory={nashHistory} />
          </div>
        </div>
      )}

      {/* Concession log */}
      {concessions.length > 0 && (
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Concession Log</div>
              <div className="card-subtitle">
                Recorded flexibility-scaled water demand reductions offered by agents
              </div>
            </div>
            <Badge variant="neutral">{concessions.length} concessions</Badge>
          </div>
          <ConcessionTable concessions={concessions} />
        </div>
      )}

      {/* Negotiation theory context */}
      {explanations?.negotiation_explanation && (
        <div className="card" style={{ background: '#f8fafc' }}>
          <div className="card-header">
            <div className="card-title" style={{ fontSize: '13px' }}>
              Negotiation Algorithm — Technical Notes
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
              gap: '12px',
            }}
          >
            <div
              style={{
                padding: '12px 14px',
                background: '#ffffff',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <div
                style={{
                  fontWeight: 700,
                  fontSize: '12px',
                  color: 'var(--color-primary-dark)',
                  marginBottom: '4px',
                }}
              >
                BATNA (Best Alternative)
              </div>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)', margin: 0, lineHeight: '1.5' }}>
                Each agent's minimum acceptable allocation — the survival floor computed from
                FAO-56 minimum crop water requirement. No agreement can go below this threshold.
              </p>
              {batnaExplanations.length > 0 && (
                <div
                  style={{ fontSize: '11px', color: 'var(--text-subtle)', marginTop: '6px' }}
                >
                  BATNA floor enforced for {batnaExplanations.length} farmer agents.
                </div>
              )}
            </div>

            <div
              style={{
                padding: '12px 14px',
                background: '#ffffff',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <div
                style={{
                  fontWeight: 700,
                  fontSize: '12px',
                  color: 'var(--color-primary-dark)',
                  marginBottom: '4px',
                }}
              >
                Nash-Inspired Objective
              </div>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)', margin: 0, lineHeight: '1.5' }}>
                The negotiation objective uses a surplus-based logarithmic formulation inspired
                by Nash bargaining. <strong>It is not a full Nash Bargaining Solution</strong> —
                a formal NBS requires convex utility sets and is not guaranteed here.
              </p>
              {explanations.negotiation_explanation.nash_objective_explanation && (
                <div
                  style={{
                    fontSize: '11px',
                    color: 'var(--text-subtle)',
                    marginTop: '6px',
                    fontFamily: 'monospace',
                  }}
                >
                  {explanations.negotiation_explanation.nash_objective_explanation.formula}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Disclaimer */}
      <div className="academic-disclaimer">
        <Info size={14} className="academic-disclaimer-icon" />
        <span>
          <strong>Simulation disclaimer:</strong> Negotiation outcomes are produced by
          synthetic autonomous agents operating on algorithmically generated demand profiles.
          Results represent mediation protocol behaviour under controlled simulation, not real
          farmer negotiation outcomes.
        </span>
      </div>
    </div>
  );
};
