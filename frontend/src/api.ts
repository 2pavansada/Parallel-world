import type { components } from './contract';

type Schema = components['schemas'];
export type Layout = Schema['CampusLayoutResponse'];
export type Building = Schema['Building'];
export type Room = Schema['Room'];
export type Summary = Schema['CampusSummaryResponse'];
export type World = Schema['World'];
export type Solution = Schema['OptimizationSolution'];
export type Job = Schema['JobStatusResponse'];
export type Metrics = Schema['WorldMetrics'];
export type ParseResult = Schema['ParseScenarioResponse'];
export type Timetable = Schema['TimetableResponse'];
export type MovementResponse = Schema['MovementResponse'];
export type MovementTransition = Schema['MovementTransition'];
export type RecoveryStrategy = Schema['OptimizationStrategy'];
export type DecisionExplanation = Schema['DecisionExplanation'];
export const strategyLabels: Record<RecoveryStrategy, string> = {
  minimize_disruption: 'Minimize Disruption',
  minimize_walking: 'Minimize Student Walking Distance',
  balance_utilization: 'Balance Resource Utilization',
};

export const base = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') ?? '';

export class RequestError extends Error {
  constructor(readonly status: number, message: string) { super(message); }
}

export async function request<T>(path: string, body?: object, signal?: AbortSignal, method = body ? 'POST' : 'GET'): Promise<T> {
  const response = await fetch(base + '/api' + path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    signal,
  }).catch(error => {
    if (signal?.aborted) throw error;
    throw new Error('Could not reach the campus service. Check the connection and try again.');
  });
  if (!response.ok) {
    const failure = await response.json().catch(() => null);
    const issues = failure?.error?.details?.issues;
    throw new RequestError(response.status, issues?.length ? issues.map((issue: { location: string[]; message: string }) =>
      issue.location.slice(1).join(' / ') + ' ' + issue.message.replace(/^Value error, /, '')).join(' · ')
      : failure?.error?.message ?? 'The campus service is unavailable. Try again.');
  }
  return response.json() as Promise<T>;
}

export const api = {
  decisions: (campus: string, scenario: string, solution: string, signal: AbortSignal) =>
    request<DecisionExplanation>(`/campus/${campus}/reports/decisions/${scenario}/${solution}`, undefined, signal),
  health: (signal: AbortSignal) => request<Schema['HealthResponse']>('/health', undefined, signal),
  generate: () => request<Schema['GenerateCampusResponse']>('/campus/generate', { seed: 2026 }),
  layout: (id: string) => request<Layout>(`/campus/${id}/layout`),
  summary: (id: string) => request<Summary>(`/campus/${id}/summary`),
  current: (id: string) => request<World>(`/campus/${id}/current`),
  parse: (id: string, statement: string) => request<ParseResult>('/scenarios/parse', { campus_id: id, statement }),
  confirm: (id: string, statement: string, events: ParseResult['events']) =>
    request<Schema['ConfirmScenarioResponse']>('/scenarios', {
      campus_id: id, name: statement.trim().slice(0, 80) || 'Structured scenario', original_statement: statement.trim() || null, events,
    }),
  simulate: (id: string) => request<World>(`/scenarios/${id}/simulate`, {}),
  optimize: (id: string, world: string, strategy: RecoveryStrategy) => request<Schema['StartOptimizationResponse']>(
    '/jobs/optimize', { scenario_id: id, problem_world_id: world, strategy, time_limit_seconds: 30 },
  ),
  job: async (id: string, signal: AbortSignal) => {
    try {
      return await request<Job>(`/jobs/${id}`, undefined, signal);
    } catch (error) {
      if (error instanceof RequestError && error.status === 404) {
        throw new RequestError(404, 'This optimization job is no longer tracked. Check Report Center for a saved result or rerun optimization.');
      }
      throw error;
    }
  },
  solution: (id: string, signal: AbortSignal) => request<Solution>(`/solutions/${id}`, undefined, signal),
  timetable: (id: string, signal?: AbortSignal) => request<Timetable>(`/worlds/${id}/timetable`, undefined, signal),
  movement: (id: string, cohort: string, day: string, signal: AbortSignal) => {
    const query = new URLSearchParams();
    if (cohort) query.set('cohort_id', cohort);
    if (day) query.set('day', day);
    return request<MovementResponse>(`/worlds/${id}/movement?${query}`, undefined, signal);
  },
};
