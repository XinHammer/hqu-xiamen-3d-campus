export interface BuildingFeature {
  id: string;
  name: string;
  signCode?: string;
  btype: string;
  category:
    | 'admin_tower'
    | 'admin_podium'
    | 'conference'
    | 'corridor_spine'
    | 'library'
    | 'academic_lab'
    | 'academic_center'
    | 'teaching_ag'
    | 'teaching_red_core'
    | 'canteen'
    | 'dormitory'
    | 'gate_wing'
    | 'sports_hall'
    | 'lin_rotunda'
    | 'stadium_stand'
    | 'campus_misc'
    | 'city_commercial'
    | 'city_highrise'
    | 'city_context';
  outer: [number, number][];
  holes: [number, number][][];
  center: [number, number];
  area: number;
  inCampus: boolean;
  height: number;
  floors: number;
  roof: string;
  landmark: boolean;
}

export interface WaterFeature {
  id: string;
  kind: 'bailu_lake' | 'gate_basin' | 'campus_pond';
  name: string;
  outer: [number, number][];
  center: [number, number];
}

export interface IslandFeature {
  id: string;
  name: string;
  center: [number, number];
  rx: number;
  rz: number;
  rot: number;
  outer?: [number, number][];
}

export interface BridgeFeature {
  id: string;
  name: string;
  p0: [number, number];
  p1: [number, number];
  width: number;
  archH: number;
}

export interface StreamFeature {
  id: string;
  points: [number, number][];
  width: number;
}

export interface RoadFeature {
  id: string;
  name: string;
  highway: string;
  tier?: 'boulevard' | 'arterial' | 'municipal' | 'campus_main' | 'campus_branch' | 'walkway';
  oneway?: boolean;
  width: number;
  bridge: boolean;
  points: [number, number][];
}

export interface JunctionFeature {
  pos: [number, number];
  radius: number;
  tier: string;
}

export interface PolygonFeature {
  id: string;
  outer: [number, number][];
  holes?: [number, number][][];
  center: [number, number];
  sport?: string;
}

export interface LandmarkDef {
  id: string;
  name: string;
  short: string;
  desc: string;
  target: [number, number, number];
  walkPos: [number, number, number];
  walkYaw: number;
  dronePos: [number, number, number];
  v4AssetId?: string;
  zoneTag?: string;
}

export interface CampusData {
  meta: {
    name: string;
    address: string;
    lat0: number;
    lon0: number;
  };
  campusBoundary: [number, number][];
  buildings: BuildingFeature[];
  waters: WaterFeature[];
  islands: IslandFeature[];
  bridges: BridgeFeature[];
  streams: StreamFeature[];
  roads: RoadFeature[];
  junctions?: JunctionFeature[];
  grasses: PolygonFeature[];
  pitches: PolygonFeature[];
  tracks: PolygonFeature[];
  pois: { name: string; pos: [number, number]; tags: Record<string, string> }[];
  landmarks: LandmarkDef[];
}

export type TimeOfDay = 'dawn' | 'day' | 'golden' | 'sunset' | 'night';
export type ViewMode = 'fpv' | 'tpv' | 'drone' | 'cinema';

export interface ColliderBox {
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
  poly?: [number, number][];
}
