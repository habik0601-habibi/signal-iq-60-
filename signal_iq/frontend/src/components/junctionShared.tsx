import React from 'react';
import { APPROACHES, intersections } from '../data/intersections';

const POLICY_TEXT: Record<string, string> = {
  rl_ppo: 'RL agent (PPO)',
  rl_dqn: 'RL agent (DQN)',
  rule_based_fallback: 'Rule-based (no RL model found)',
  rule_based: 'Rule-based controller',
  fixed_time: 'Fixed-time plan',
};

export const policyName = (p?: string) => (p ? POLICY_TEXT[p] || p : 'unknown');
export const junctionName = (iid: string) => intersections.find((j) => j.id === iid)?.name || iid;
export const roadNames = (iid: string) => {
  const roads = intersections.find((j) => j.id === iid)?.roads || [];
  return APPROACHES.map((a, i) => roads[i] || a);
};

export function controlHeadline(edge: any, names: string[]): string {
  const emergency = edge.online ? edge.emergency : null;
  if (emergency) return `Emergency priority for ${names[emergency.approach]}`;
  if (edge.control === 'override') return 'Manual override';
  if (edge.control === 'all_red') return 'All-red hold';
  return `${policyName(edge.policy)} in control`;
}

export function ApproachTable({ signalState, metrics, names }: {
  signalState: Record<string, any>; metrics: Record<string, any>; names: string[];
}) {
  return (
    <table className="approach-table">
      <thead>
        <tr><th scope="col">Road</th><th scope="col">Light</th><th scope="col">In view</th><th scope="col">Stopped</th><th scope="col">Avg wait</th></tr>
      </thead>
      <tbody>
        {APPROACHES.map((a, i) => {
          const lane = `lane_${i}`;
          const m = metrics[lane] || {};
          const s = signalState[lane] || {};
          const stopped = Math.round(m.queue_length ?? 0);
          return (
            <tr key={lane}>
              <th scope="row" title={names[i]}>{a}</th>
              <td><span className={`lamp lamp-${(s.signal || 'RED').toLowerCase()}`} aria-label={s.signal || 'RED'} /></td>
              <td>{Math.round(m.count ?? 0)}</td>
              <td>
                <span className="qbar" aria-hidden="true"><span style={{ width: `${Math.min(100, stopped * 6)}%` }} /></span>
                {stopped}
              </td>
              <td>{Math.round(m.avg_wait_time ?? 0)} s</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
