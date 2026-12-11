import type { Layout, World } from './api';

export type Availability = 'available' | 'partial' | 'unavailable';

export const availabilityLabel: Record<Availability, string> = {
  available: 'Available',
  partial: 'Partially restricted',
  unavailable: 'Unavailable',
};

export function campusAvailability(layout: Layout | undefined, world: World | undefined, slotId: string) {
  const rooms = new Map<string, Availability>();
  const floors = new Map<string, Map<number, Availability>>();
  const buildings = new Map<string, Availability>();
  const effects = new Map(
    (world?.world_type !== 'current' ? world?.resource_effects ?? [] : [])
      .filter((effect) => effect.resource_type === 'room' && effect.slot_id === slotId)
      .map((effect) => [effect.resource_id, effect]),
  );
  const aggregate = (statuses: Availability[]): Availability => {
    if (statuses.every((status) => status === 'available')) return 'available';
    return statuses.every((status) => status === 'unavailable') ? 'unavailable' : 'partial';
  };

  if (!layout) return { rooms, floors, buildings, effects };
  for (const room of layout.rooms) {
    const effect = effects.get(room.id);
    const status = effect?.unavailable || effect?.capacity_limit === 0 ? 'unavailable'
      : effect ? 'partial' : 'available';
    rooms.set(room.id, status);
  }
  for (const building of layout.buildings) {
    const buildingRooms = layout.rooms.filter((room) => room.building_id === building.id);
    const floorStatuses = new Map<number, Availability>();
    for (let floor = 1; floor <= building.floors; floor++) {
      floorStatuses.set(floor, aggregate(buildingRooms.filter((room) => room.floor_number === floor)
        .map((room) => rooms.get(room.id)!)));
    }
    floors.set(building.id, floorStatuses);
    buildings.set(building.id, aggregate(buildingRooms.map((room) => rooms.get(room.id)!)));
  }
  return { rooms, floors, buildings, effects };
}

export type CampusAvailability = ReturnType<typeof campusAvailability>;
