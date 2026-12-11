import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import type { TwinProps } from './Twin';
import { availabilityLabel, type Availability } from './restrictions';
import { routeOnFloor, type RoutePath } from './movement';

const restrictionColor: Record<Exclude<Availability, 'available'>, string> = {
  partial: '#d89b43',
  unavailable: '#d95a62',
};

export function mountScene(host: HTMLElement, read: () => TwinProps) {
  const { layout } = read();
  const renderer = new T.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.7));
  renderer.outputColorSpace = T.SRGBColorSpace;
  host.prepend(renderer.domElement);
  const scene = new T.Scene();
  const camera = new T.OrthographicCamera();
  const bounds = new T.Box3();
  for (const b of layout.buildings) {
    bounds.expandByPoint(new T.Vector3(b.origin.x, 0, b.origin.y));
    bounds.expandByPoint(new T.Vector3(b.origin.x + b.width, 0, b.origin.y + b.depth));
  }
  const center = bounds.getCenter(new T.Vector3());
  const size = bounds.getSize(new T.Vector3());
  camera.position.copy(center).add(new T.Vector3(108, 103, 122));
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.copy(center).add(new T.Vector3(0, 4, 0));
  controls.maxPolarAngle = Math.PI * 0.47;
  controls.minZoom = .72;
  controls.maxZoom = 3;
  controls.update();

  const stageMaterial = new T.MeshStandardMaterial({ color: '#243743', roughness: .95 });
  function box(w: number, h: number, d: number, x: number, y: number, z: number, material: T.Material, parent: T.Object3D = scene) {
    const mesh = new T.Mesh(new T.BoxGeometry(w, h, d), material);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  }
  box(size.x + 16, 1.6, size.z + 16, center.x, -.9, center.z, stageMaterial);
  const grid = new T.GridHelper(240, 48, '#354e63', '#2a3d50');
  grid.position.copy(center).setY(-1.75);
  scene.add(grid);
  const stageGrid = new T.GridHelper(100, 20, '#526978', '#354951');
  stageGrid.scale.z = .8;
  stageGrid.position.copy(center).setY(-.08);
  scene.add(stageGrid);

  const pathPositions: number[] = [];
  const nodes = new Map(layout.navigation_graph.nodes.map((n) => [n.id, n]));
  const pathway = new T.MeshStandardMaterial({ color: '#647b81', roughness: .95 });
  for (const edge of layout.navigation_graph.edges) {
    const a = nodes.get(edge.source), b = nodes.get(edge.target);
    if (a && b && (a.node_type === 'outdoor' || b.node_type === 'outdoor')) {
      pathPositions.push(a.x, .08, a.y, b.x, .08, b.y);
      const length = Math.hypot(b.x - a.x, b.y - a.y);
      if (length > 0) box(length, .08, 2.1, (a.x + b.x) / 2, .02, (a.y + b.y) / 2, pathway)
        .rotation.y = -Math.atan2(b.y - a.y, b.x - a.x);
    }
  }
  const pathGeometry = new T.BufferGeometry();
  pathGeometry.setAttribute('position', new T.Float32BufferAttribute(pathPositions, 3));
  scene.add(new T.LineSegments(pathGeometry, new T.LineBasicMaterial({ color: '#90aa9e' })));

  scene.add(new T.HemisphereLight('#d6edff', '#253444', 1.55));
  const light = new T.DirectionalLight('#fff3e1', 2.65);
  light.position.set(-30, 85, 50);
  scene.add(light);
  const hitMeshes: T.Mesh[] = [];
  const shade = new T.MeshStandardMaterial({ color: '#172632', roughness: 1 });
  const planting = new T.MeshStandardMaterial({ color: '#376c66', roughness: 1 });
  const foliage = new T.IcosahedronGeometry(1.35, 0);
  const trees = new T.InstancedMesh(foliage, planting, layout.buildings.length * 5);
  let treeIndex = 0;
  scene.add(trees);
  const terrain = new T.MeshStandardMaterial({ color: '#2e5253', roughness: 1 });
  const corridorMaterial = new T.MeshStandardMaterial({ color: '#a8b6b4', roughness: .95 });
  const labels = layout.buildings.map((b) => {
    const x = b.origin.x + b.width / 2, z = b.origin.y + b.depth / 2;
    const height = b.floors * b.floor_height;
    const exterior = new T.Group();
    scene.add(exterior);
    const volume = (width: number, height: number, depth: number, x: number, y: number, z: number, material: T.Material) =>
      box(width, height, depth, x, y, z, material, exterior);
    const shell = new T.MeshStandardMaterial({ color: '#557c8c', roughness: .86 });
    const roof = new T.MeshStandardMaterial({ color: '#718d93', roughness: .9 });
    const band = new T.MeshStandardMaterial({ color: '#263c49', roughness: .8 });
    const glass = new T.MeshStandardMaterial({ color: '#243e4e', roughness: .55 });
    const base = new T.MeshStandardMaterial({ color: '#466168', roughness: .9 });
    volume(b.width + 5, .09, b.depth + 5, x + .8, -.02, z + 1.1, shade);
    volume(b.width + 3, .34, b.depth + 3, x, .04, z, base);
    volume(b.width - 1, .18, 3.4, x, 0, z + b.depth / 2 + 3.4, terrain);
    for (let index = 0; index < 5; index++) {
      const transform = new T.Matrix4().makeTranslation(b.origin.x + (index + 1) * b.width / 6, 1.3, z + b.depth / 2 + 3.4);
      trees.setMatrixAt(treeIndex++, transform);
    }
    const floorBands: T.MeshStandardMaterial[] = [];
    for (let floor = 0; floor < b.floors; floor++) {
      const floorY = floor * b.floor_height;
      const wall = volume(b.width, b.floor_height - .23, b.depth, x, floorY + b.floor_height / 2, z, shell);
      wall.userData.id = b.id;
      hitMeshes.push(wall);
      const floorBand = band.clone();
      floorBands.push(floorBand);
      volume(b.width + .5, .28, b.depth + .5, x, floorY + .13, z, floorBand);
      for (let column = 3; column < b.width - 1; column += 4) {
        volume(2.5, 1.56, .16, b.origin.x + column, floorY + 2.02, z + b.depth / 2, glass);
      }
      for (let column = 3; column < b.depth - 1; column += 4) {
        volume(.16, 1.56, 2.45, x + b.width / 2, floorY + 2.02, b.origin.y + column, glass);
      }
    }
    volume(.22, 2.6, 3.4, b.origin.x, 1.35, z, glass);
    volume(1.5, .2, 4.1, b.origin.x - .45, 2.75, z, band);
    const roofMesh = volume(b.width + .65, .48, b.depth + .65, x, height + .08, z, roof);
    volume(b.width - 2.2, .14, b.depth - 2.2, x, height + .33, z, band);
    volume(b.width * .25, .7, b.depth * .31, x - b.width * .18, height + .7, z - b.depth * .12, roof);
    roofMesh.userData.id = b.id;
    hitMeshes.push(roofMesh);
    const rim = new T.EdgesGeometry(roofMesh.geometry);
    const lines = new T.LineSegments(rim, new T.LineBasicMaterial({ color: '#9bbbc2' }));
    lines.position.copy(roofMesh.position);
    exterior.add(lines);
    const label = document.createElement('span');
    label.className = 'scene-label';
    label.textContent = b.name;
    host.append(label);
    const floorGroups = layout.floors.filter((floor) => floor.building_id === b.id).map((floor) => {
      const group = new T.Group();
      const rect = floor.corridor;
      const elevation = (floor.floor_number - 1) * b.floor_height;
      const slab = box(b.width, .28, b.depth, x, elevation, z, band.clone(), group);
      box(rect.width, .1, rect.depth, b.origin.x + rect.x + rect.width / 2, elevation + .18,
        b.origin.y + rect.y + rect.depth / 2, corridorMaterial, group);
      const roomMeshes = layout.rooms.filter((item) => item.building_id === b.id && item.floor_number === floor.floor_number).map((room) => {
        const r = room.rect;
        const mesh = box(r.width - .28, .8, r.depth - .28, b.origin.x + r.x + r.width / 2, elevation + .58,
          b.origin.y + r.y + r.depth / 2, new T.MeshStandardMaterial({ color: '#5697aa', roughness: .87 }), group);
        return { room, mesh };
      });
      group.visible = false;
      scene.add(group);
      return { number: floor.floor_number, group, slab, roomMeshes };
    });
    return { id: b.id, name: b.name, color: b.color, height, floorHeight: b.floor_height, shell, roof, base, lines, label,
      exterior, floorGroups, floorBands, position: new T.Vector3(x, height + 4, z) };
  });

  const point = new T.Vector3();
  const routeMaterial = new T.LineBasicMaterial({ color: '#d1adff', depthTest: false });
  const movementLine = new T.LineSegments(new T.BufferGeometry(), routeMaterial);
  movementLine.renderOrder = 10;
  const movementMarker = new T.Mesh(
    new T.SphereGeometry(.65, 12, 8), new T.MeshBasicMaterial({ color: '#f2dfff', depthTest: false }),
  );
  movementMarker.renderOrder = 11;
  scene.add(movementLine, movementMarker);
  let previousPath: RoutePath | undefined;
  let previousFloor = '';
  function drawMovement() {
    const { movement, isolated, selected, floor } = read();
    const key = isolated ? `${selected}:${floor}` : '';
    if (movement?.path !== previousPath || key !== previousFloor) {
      const positions = movement ? routeOnFloor(movement.path, isolated ? selected : undefined, floor)
        .flatMap(segment => segment.flatMap(node => [node.x, node.elevation + .35, node.y])) : [];
      movementLine.geometry.dispose();
      movementLine.geometry = new T.BufferGeometry();
      movementLine.geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
      previousPath = movement?.path;
      previousFloor = key;
    }
    movementLine.visible = Boolean(movement?.path.length);
    const marker = movement?.marker;
    const building = isolated ? layout.buildings.find(item => item.id === selected) : undefined;
    movementMarker.visible = Boolean(marker && (!building || (
      marker.x >= building.origin.x && marker.x <= building.origin.x + building.width
      && marker.y >= building.origin.y && marker.y <= building.origin.y + building.depth
      && Math.abs(marker.elevation - (floor - 1) * building.floor_height) < .01
    )));
    if (marker) movementMarker.position.set(marker.x, marker.elevation + .7, marker.y);
  }
  function draw() {
    const { selected, selectedRoom, availability, floor, isolated, world } = read();
    const accents = { current: '#7ce4fd', problem: '#ffd094', optimized: '#93f4bc' };
    const { clientWidth: width, clientHeight: height } = host;
    for (const item of labels) {
      const active = selected === item.id;
      const buildingStatus = availability.buildings.get(item.id) ?? 'available';
      const floorStatuses = availability.floors.get(item.id);
      const status = isolated ? floorStatuses?.get(floor) ?? 'available' : buildingStatus;
      const tint = buildingStatus === 'available' ? undefined : restrictionColor[buildingStatus];
      item.exterior.visible = !isolated;
      item.label.hidden = isolated && !active;
      item.floorGroups.forEach(({ number, group, slab, roomMeshes }) => {
        group.visible = isolated && active && number === floor;
        if (!group.visible) return;
        const floorStatus = floorStatuses?.get(number) ?? 'available';
        (slab.material as T.MeshStandardMaterial).color.set(floorStatus === 'available' ? '#263c49' : restrictionColor[floorStatus]);
        for (const { room, mesh } of roomMeshes) {
          const roomStatus = availability.rooms.get(room.id) ?? 'available';
          const material = mesh.material as T.MeshStandardMaterial;
          material.color.set(roomStatus === 'available' ? '#5697aa' : restrictionColor[roomStatus]);
          material.emissive.set(room.id === selectedRoom ? '#315a70' : '#000000');
        }
      });
      item.floorBands.forEach((material, index) => {
        const floorStatus = floorStatuses?.get(index + 1) ?? 'available';
        material.color.set(floorStatus === 'available' ? '#263c49' : restrictionColor[floorStatus]);
      });
      item.shell.color.set(tint ?? item.color ?? (active ? '#5b948d' : '#557c8c'));
      item.roof.color.set(tint ?? (active ? '#7db0a3' : '#718d93'));
      item.base.color.set(tint ?? (active ? '#80b89d' : '#466168'));
      item.lines.material.color.set(active ? accents[world] : '#93b3ba');
      point.copy(item.position).setY(isolated ? (floor - 1) * item.floorHeight + 2.5 : item.height + 4).project(camera);
      item.label.style.transform = `translate(${(point.x + 1) * width / 2}px, ${(1 - point.y) * height / 2}px) translate(-50%, -50%)`;
      item.label.classList.toggle('active', active);
      item.label.dataset.availability = status;
      const location = active && isolated ? `${item.name} · Floor ${floor}` : item.name;
      item.label.textContent = status === 'available' ? location : `${location} · ${availabilityLabel[status]}`;
    }
    trees.visible = !isolated;
    drawMovement();
    renderer.render(scene, camera);
  }

  function resize() {
    const width = Math.max(1, host.clientWidth), height = Math.max(1, host.clientHeight);
    const aspect = width / height;
    const frame = Math.max(size.x * .71, size.x * .84 / aspect);
    camera.left = -frame * aspect;
    camera.right = frame * aspect;
    camera.top = frame;
    camera.bottom = -frame;
    camera.near = .1;
    camera.far = 650;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height);
    draw();
  }

  const resizeObserver = new ResizeObserver(resize);
  resizeObserver.observe(host);
  const raycaster = new T.Raycaster();
  const pointer = new T.Vector2();
  let downX = 0, downY = 0;
  let cameraSelection = '';
  let isolated = false;
  const onDown = (event: PointerEvent) => { downX = event.clientX; downY = event.clientY; };
  const onUp = (event: PointerEvent) => {
    if (Math.hypot(event.clientX - downX, event.clientY - downY) > 5) return;
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, -(event.clientY - rect.top) / rect.height * 2 + 1);
    raycaster.setFromCamera(pointer, camera);
    const state = read();
    if (state.isolated) {
      const floorGroup = labels.find((item) => item.id === state.selected)?.floorGroups.find((item) => item.number === state.floor);
      const roomMeshes = floorGroup?.roomMeshes ?? [];
      const hit = raycaster.intersectObjects(roomMeshes.map(({ mesh }) => mesh))[0];
      const room = roomMeshes.find(({ mesh }) => mesh === hit?.object)?.room;
      if (room) state.onSelectRoom(room);
      return;
    }
    const hit = raycaster.intersectObjects(hitMeshes)[0];
    if (hit) read().onSelect(hit.object.userData.id);
  };
  renderer.domElement.addEventListener('pointerdown', onDown);
  renderer.domElement.addEventListener('pointerup', onUp);
  controls.addEventListener('change', draw);
  function refresh() {
    const state = read();
    const nextSelection = `${state.selected}:${state.floor}`;
    if (isolated !== state.isolated || (state.isolated && cameraSelection !== nextSelection)) {
      const building = layout.buildings.find((b) => b.id === state.selected);
      if (building) {
        controls.target.copy(state.isolated
          ? new T.Vector3(building.origin.x + building.width / 2, (state.floor - 1) * building.floor_height, building.origin.y + building.depth / 2)
          : center.clone().add(new T.Vector3(0, 4, 0)));
        camera.position.copy(controls.target).add(new T.Vector3(108, 103, 122));
        camera.zoom = state.isolated ? 2.25 : 1;
        camera.updateProjectionMatrix();
        controls.update();
      }
    }
    isolated = state.isolated;
    cameraSelection = nextSelection;
    draw();
  }
  resize();
  refresh();
  function dispose() {
    resizeObserver.disconnect();
    controls.dispose();
    renderer.domElement.removeEventListener('pointerdown', onDown);
    renderer.domElement.removeEventListener('pointerup', onUp);
    const materials = new Set<T.Material>();
    scene.traverse((object) => {
      if (object instanceof T.Mesh || object instanceof T.LineSegments) {
        object.geometry.dispose();
        for (const material of [object.material].flat()) materials.add(material);
      }
    });
    materials.forEach((material) => material.dispose());
    renderer.dispose();
    renderer.domElement.remove();
    labels.forEach(({ label }) => label.remove());
  }
  return { refresh, dispose };
}
