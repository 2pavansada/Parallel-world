import { strategyLabels, type DecisionExplanation } from './api';

export const decisionLabel = (value: string) => value.replaceAll('_', ' ');
export const bookingText = (booking: DecisionExplanation['decisions'][number]['original']) => booking
  ? `${booking.room} · ${booking.building}, floor ${booking.floor} · ${booking.day} P${booking.periods.join(', ')} · ${booking.faculty}`
  : 'No assignment';

export function decisionFacts(data: DecisionExplanation): [string, string | number][] {
  return [
    ['Strategy', strategyLabels[data.strategy]], ['Solver status', decisionLabel(data.solver_status)],
    ['Recovery status', decisionLabel(data.recovery_status)], ['Runtime (s)', data.runtime_seconds],
    ['Independent verification', data.verification ? data.verification.passed ? 'Passed' : 'Failed' : 'Unavailable'],
    ...(data.original_solver_status ? [['Original solver status', decisionLabel(data.original_solver_status)] as [string, string]] : []),
    ...(data.verification ? [['Verified hard violations', data.verification.hard_violations] as [string, number]] : []),
  ];
}
