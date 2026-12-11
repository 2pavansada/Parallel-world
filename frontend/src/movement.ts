import type { MovementTransition, World } from './api';

export type RoutePath = MovementTransition['path'];
export type RouteMarker = { x: number; y: number; elevation: number };
export type MovementOverlay = { path: RoutePath; marker: RouteMarker | null };

export function markerAt(path: RoutePath, progress: number): RouteMarker | null {
  if (!path.length) return null;
  const distance = path[path.length - 1].distance_from_origin_m * Math.max(0, Math.min(1, progress));
  const index = path.findIndex((step) => step.distance_from_origin_m >= distance);
  const end = path[index];
  const start = path[index - 1];
  if (!start) return end.node;
  const fraction = (distance - start.distance_from_origin_m) /
    (end.distance_from_origin_m - start.distance_from_origin_m);
  return {
    x: start.node.x + (end.node.x - start.node.x) * fraction,
    y: start.node.y + (end.node.y - start.node.y) * fraction,
    elevation: start.node.elevation + (end.node.elevation - start.node.elevation) * fraction,
  };
}

export function routeOnFloor(path: RoutePath, buildingId?: string, floor?: number) {
  return path.slice(1).flatMap((end, index) => {
    const start = path[index];
    const visible = (step: RoutePath[number]) =>
      !buildingId || (step.node.building_id === buildingId && step.node.floor_number === floor);
    return visible(start) && visible(end) ? [[start.node, end.node] as const] : [];
  });
}

export function walkingDifference(baseline?: World, candidate?: World) {
  const original = baseline?.metrics.estimated_walking_distance_m;
  const next = candidate?.metrics.estimated_walking_distance_m;
  if (original == null || next == null || !baseline || !candidate || baseline.campus_id !== candidate.campus_id) return null;
  const scheduled = new Set(baseline.assignments.filter(a => a.status === 'scheduled').map(a => a.session_id));
  const proposed = candidate.assignments.filter(a => a.status === 'scheduled');
  if (scheduled.size !== proposed.length || proposed.some(a => !scheduled.has(a.session_id))) return null;
  return next - original;
}

export function walkingComparison(baseline?: World, candidate?: World) {
  const change = walkingDifference(baseline, candidate);
  if (change == null) return null;
  const initial = baseline?.metrics.estimated_walking_distance_m;
  return { change, percentage: initial ? Math.abs(change) * 100 / initial : null };
}
