from __future__ import annotations

TILE_NONE = 0
TILE_FLOOR = 1
TILE_GRASS = 2
TILE_TALL_GRASS = 3
TILE_WATER = 4
TILE_WALL = 5
TILE_DOOR = 6
TILE_GYM = 7
TILE_LAB = 8
TILE_HEAL = 9
TILE_PATH = 10
TILE_TREE = 11
TILE_FLOWER = 12
TILE_ROCK = 13

TILE_INFO = {
    TILE_NONE: {"walk": False, "color": "#0a0c0f", "label": ""},
    TILE_FLOOR: {"walk": True, "color": "#d4c8a8", "label": ""},
    TILE_GRASS: {"walk": True, "color": "#58a830", "label": ""},
    TILE_TALL_GRASS: {"walk": True, "color": "#408020", "label": "tall_grass"},
    TILE_WATER: {"walk": False, "color": "#3888d0", "label": "water"},
    TILE_WALL: {"walk": False, "color": "#605848", "label": ""},
    TILE_DOOR: {"walk": True, "color": "#a08050", "label": "door"},
    TILE_GYM: {"walk": True, "color": "#c03030", "label": "gym"},
    TILE_LAB: {"walk": True, "color": "#9090c0", "label": "lab"},
    TILE_HEAL: {"walk": True, "color": "#40c8a0", "label": "heal"},
    TILE_PATH: {"walk": True, "color": "#c8b888", "label": ""},
    TILE_TREE: {"walk": False, "color": "#306020", "label": ""},
    TILE_FLOWER: {"walk": True, "color": "#60b840", "label": ""},
    TILE_ROCK: {"walk": False, "color": "#888078", "label": ""},
}

MAP_W = 30
MAP_H = 24

GRASS_TILES = {TILE_GRASS, TILE_TALL_GRASS, TILE_FLOWER}
WALKABLE = {t for t, info in TILE_INFO.items() if info["walk"]}

WORLD_MAP: list[list[int]] = [
    [11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11],
    [11,11, 2, 2, 2,12, 2,11,11, 5, 1, 1, 1, 9, 1, 1, 1, 5,11,11, 2, 2, 3, 3, 3,11,11,11,11,11],
    [11,11, 2,12,12, 2, 2,11,11, 1, 1, 1, 1, 1, 1, 1, 1, 1,11,11, 2, 3, 3, 3, 3,11,11,11,11,11],
    [11,11, 2, 2, 2, 2, 2, 5, 6, 1, 1, 1, 1, 1, 1, 1, 6, 1,10,10, 2, 3, 3, 3, 2, 2,11,11,11,11],
    [11,11, 2,12, 2, 2,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10, 2, 2, 3, 2, 2, 2,11,11,11],
    [11,11, 2, 2, 2, 2,10,11,11,11,11,10,10,10,11,11,11,11,11,10, 2, 2, 2, 2, 2, 2, 2,11,11,11],
    [11,11, 2, 2, 2, 2,10,11,11,11,11,10,10,10,11,11,11,11,11,10, 2, 2, 2, 2, 3, 3, 2,11,11,11],
    [11,11,11, 5, 6,10,10,11,11,11,11,10,10,10,11,11,11,11,11,10,10,10, 2, 2, 3, 3,10,10,11,11],
    [11,11,11, 1, 1, 1, 1, 1, 8, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,10,11,11,11,10,10,11,11,11],
    [11,11,11, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,10,11,11,11,11,10,11,11,11],
    [11,11,11, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,10,11,11,11,11,10,11,11,11],
    [11,11,11, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,10,10,11,11,11,11,10,11,11,11],
    [11,11,11, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,10,10,11,11,11,11,11,10,11,11,11],
    [11,11,11, 5, 6,10,10,11,11,11,11,10,10,10,11,11,11,11,11,10, 2, 2, 2, 3, 3, 3, 2,11,11,11],
    [11,11, 2, 2,10,10,11,11,11,11,11,10,10,10,11,11,11,11,11,10, 2, 2, 2, 3, 3, 3, 2,11,11,11],
    [11,11, 2, 2, 2, 2,10,10,10,10,10,10,10,10,10,10,10,10,10,10, 2, 2, 2, 2, 2, 2, 2,11,11,11],
    [11,11, 2, 2, 2, 2,10,11,11,11,11,11,11,11,11,11,11,11,11,10, 2, 2,12,12, 2, 2, 2,11,11,11],
    [11,11, 2,12, 2, 2,10,11,11,11,11, 7, 1, 1, 7,11,11,11,11,10, 2, 2,12,12, 2, 2,11,11,11,11],
    [11,11, 2, 2, 2, 2,10,11,11,11,11, 1, 1, 1, 1,11,11,11,11,10, 2, 2, 2, 2, 2,11,11,11,11,11],
    [11,11, 2, 2,12, 2,10,11,11,11,11,11,11,11,11,11,11,11,11,10, 2, 2, 2, 2,11,11,11,11,11,11],
    [11,11, 2, 2, 2, 2,10,10,10,10,10,10,10,10,10,10,10,10,10,10, 2,12, 2,11,11,11,11,11,11,11],
    [11,11, 2,12, 2, 2, 2, 2,10,10,10, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,11,11,11,11,11,11,11,11],
    [11,11, 2, 2, 2,12, 2, 2, 2, 2, 2, 2, 3, 3, 3, 2, 2, 2, 2, 2, 2,11,11,11,11,11,11,11,11,11],
    [11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11],
]

ENCOUNTER_TABLE = {
    "route_west": {
        "furmite": 0.30, "voltik": 0.20, "duskfang": 0.15,
        "embark": 0.12, "aquon": 0.12, "thornvine": 0.11,
    },
    "route_east": {
        "furmite": 0.15, "voltik": 0.20, "duskfang": 0.20,
        "magmagrin": 0.10, "bloomfang": 0.10, "zephyrix": 0.10, "tidalisk": 0.15,
    },
    "route_south": {
        "furmite": 0.25, "duskfang": 0.25,
        "embark": 0.15, "aquon": 0.15, "thornvine": 0.10, "voltik": 0.10,
    },
}

ZONE_MAP: dict[tuple[int, int], str] = {}
for _y in range(MAP_H):
    for _x in range(MAP_W):
        if 0 <= _x <= 6 and 0 <= _y <= 6:
            ZONE_MAP[(_x, _y)] = "route_west"
        elif 20 <= _x <= 27 and 0 <= _y <= 7:
            ZONE_MAP[(_x, _y)] = "route_east"
        elif 0 <= _x <= 8 and 13 <= _y <= 22:
            ZONE_MAP[(_x, _y)] = "route_south"

SPAWN_POINT = (8, 9)
LAB_NPC_POS = (8, 8)

NPCS = [
    {"name": "Prof. Maple", "x": 7, "y": 9, "dialogue": [
        "Welcome to the world of Aethermon!",
        "Head into the lab to choose your partner.",
        "Tall grass hides wild creatures — be ready!",
    ]},
    {"name": "Nurse Cami", "x": 13, "y": 1, "dialogue": [
        "Your creatures look tired...",
        "Let me heal them up!",
    ]},
]

GYM_LEADERS = [
    {
        "name": "Blaze",
        "title": "Fire Gym Leader",
        "x": 12, "y": 17,
        "team": [
            {"species": "embark", "level": 12},
            {"species": "magmagrin", "level": 14},
        ],
        "dialogue_win": "Your bond with your creatures is stronger than fire.",
        "badge": "Blaze Badge",
    },
]
