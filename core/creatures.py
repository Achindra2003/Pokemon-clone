from __future__ import annotations

import random
from dataclasses import dataclass, field


TYPES = ["fire", "water", "grass", "electric", "normal", "dark"]

EFFECTIVENESS = {
    ("fire", "grass"): 2.0, ("fire", "water"): 0.5, ("fire", "fire"): 0.5,
    ("water", "fire"): 2.0, ("water", "grass"): 0.5, ("water", "water"): 0.5,
    ("grass", "water"): 2.0, ("grass", "fire"): 0.5, ("grass", "grass"): 0.5,
    ("electric", "water"): 2.0, ("electric", "grass"): 0.5, ("electric", "electric"): 0.5,
    ("dark", "normal"): 1.0, ("normal", "dark"): 1.0,
}

TYPE_COLORS = {
    "fire": "#f08030", "water": "#6890f0", "grass": "#78c850",
    "electric": "#f8d030", "normal": "#a8a878", "dark": "#705848",
}


def get_effectiveness(move_type: str, defender_type: str) -> float:
    return EFFECTIVENESS.get((move_type, defender_type), 1.0)


@dataclass
class Move:
    name: str
    move_type: str
    power: int
    accuracy: int
    pp: int
    max_pp: int
    effect: str = ""
    priority: int = 0

    def to_dict(self):
        return {
            "name": self.name, "type": self.move_type, "power": self.power,
            "accuracy": self.accuracy, "pp": self.pp, "max_pp": self.max_pp,
            "effect": self.effect, "priority": self.priority,
            "color": TYPE_COLORS.get(self.move_type, "#888"),
        }


MOVES = {
    "tackle": Move("Tackle", "normal", 40, 100, 35, 35),
    "scratch": Move("Scratch", "normal", 40, 100, 35, 35),
    "ember": Move("Ember", "fire", 40, 100, 25, 25),
    "flamethrower": Move("Flamethrower", "fire", 90, 100, 15, 15),
    "fire_blast": Move("Fire Blast", "fire", 110, 85, 5, 5),
    "water_gun": Move("Water Gun", "water", 40, 100, 25, 25),
    "surf": Move("Surf", "water", 90, 100, 15, 15),
    "hydro_pump": Move("Hydro Pump", "water", 110, 80, 5, 5),
    "vine_whip": Move("Vine Whip", "grass", 45, 100, 25, 25),
    "razor_leaf": Move("Razor Leaf", "grass", 55, 95, 25, 25),
    "solar_beam": Move("Solar Beam", "grass", 120, 100, 10, 10),
    "thunder_shock": Move("Thunder Shock", "electric", 40, 100, 30, 30),
    "thunderbolt": Move("Thunderbolt", "electric", 90, 100, 15, 15),
    "thunder": Move("Thunder", "electric", 110, 70, 10, 10),
    "bite": Move("Bite", "dark", 60, 100, 25, 25),
    "crunch": Move("Crunch", "dark", 80, 100, 15, 15),
    "quick_attack": Move("Quick Attack", "normal", 40, 100, 30, 30, priority=1),
    "slam": Move("Slam", "normal", 80, 75, 20, 20),
    "growl": Move("Growl", "normal", 0, 100, 40, 40, effect="atk_down"),
    "leer": Move("Leer", "normal", 0, 100, 30, 30, effect="def_down"),
    "recover": Move("Recover", "normal", 0, 100, 10, 10, effect="heal_half"),
}


@dataclass
class Species:
    id: str
    name: str
    types: list[str]
    base_hp: int
    base_atk: int
    base_def: int
    base_spatk: int
    base_spdef: int
    base_speed: int
    learnset: list[str]
    catch_rate: int = 45
    body_shape: str = "quadruped"
    palette: dict[str, str] = field(default_factory=dict)

    def calc_stat(self, base: int, level: int, is_hp: bool = False) -> int:
        if is_hp:
            return int((2 * base * level) / 100) + level + 10
        return int((2 * base * level) / 100) + 5

    def to_dict(self):
        return {
            "id": self.id, "name": self.name, "types": self.types,
            "catch_rate": self.catch_rate, "body_shape": self.body_shape,
            "palette": self.palette,
        }


SPECIES = {
    "embark": Species(
        id="embark", name="Embark", types=["fire"],
        base_hp=45, base_atk=52, base_def=43, base_spatk=60, base_spdef=50, base_speed=65,
        learnset=["scratch", "ember", "bite", "flamethrower", "fire_blast"],
        catch_rate=45, body_shape="quadruped",
        palette={"body": "#f08030", "belly": "#f8d030", "eyes": "#fff"},
    ),
    "aquon": Species(
        id="aquon", name="Aquon", types=["water"],
        base_hp=50, base_atk=48, base_def=55, base_spatk=62, base_spdef=60, base_speed=43,
        learnset=["tackle", "water_gun", "bite", "surf", "hydro_pump"],
        catch_rate=45, body_shape="quadruped",
        palette={"body": "#6890f0", "belly": "#98d8d8", "eyes": "#fff"},
    ),
    "thornvine": Species(
        id="thornvine", name="Thornvine", types=["grass"],
        base_hp=50, base_atk=55, base_def=50, base_spatk=45, base_spdef=55, base_speed=40,
        learnset=["tackle", "vine_whip", "razor_leaf", "solar_beam", "slam"],
        catch_rate=45, body_shape="quadruped",
        palette={"body": "#78c850", "belly": "#a8d870", "eyes": "#fff"},
    ),
    "voltik": Species(
        id="voltik", name="Voltik", types=["electric"],
        base_hp=40, base_atk=45, base_def=35, base_spatk=55, base_spdef=40, base_speed=70,
        learnset=["quick_attack", "thunder_shock", "thunderbolt", "thunder", "slam"],
        catch_rate=45, body_shape="bipedal_small",
        palette={"body": "#f8d030", "cheeks": "#f08030", "eyes": "#333"},
    ),
    "duskfang": Species(
        id="duskfang", name="Duskfang", types=["dark"],
        base_hp=55, base_atk=60, base_def=45, base_spatk=50, base_spdef=50, base_speed=55,
        learnset=["scratch", "bite", "crunch", "quick_attack", "slam"],
        catch_rate=40, body_shape="quadruped",
        palette={"body": "#705848", "belly": "#a8a878", "eyes": "#f08030"},
    ),
    "furmite": Species(
        id="furmite", name="Furmite", types=["normal"],
        base_hp=55, base_atk=40, base_def=50, base_spatk=35, base_spdef=45, base_speed=50,
        learnset=["tackle", "quick_attack", "growl", "slam", "recover"],
        catch_rate=55, body_shape="bipedal_small",
        palette={"body": "#c6b88a", "belly": "#e8dcc8", "eyes": "#333"},
    ),
    "magmagrin": Species(
        id="magmagrin", name="Magmagrin", types=["fire"],
        base_hp=60, base_atk=65, base_def=55, base_spatk=70, base_spdef=55, base_speed=40,
        learnset=["ember", "bite", "flamethrower", "fire_blast", "leer"],
        catch_rate=35, body_shape="bipedal_large",
        palette={"body": "#c83030", "belly": "#f08030", "eyes": "#f8d030"},
    ),
    "tidalisk": Species(
        id="tidalisk", name="Tidalisk", types=["water"],
        base_hp=65, base_atk=55, base_def=65, base_spatk=70, base_spdef=65, base_speed=35,
        learnset=["water_gun", "bite", "surf", "hydro_pump", "leer"],
        catch_rate=35, body_shape="serpentine",
        palette={"body": "#4868c8", "belly": "#88b8f0", "eyes": "#f8d030"},
    ),
    "bloomfang": Species(
        id="bloomfang", name="Bloomfang", types=["grass"],
        base_hp=60, base_atk=65, base_def=55, base_spatk=70, base_spdef=55, base_speed=50,
        learnset=["vine_whip", "razor_leaf", "solar_beam", "slam", "growl"],
        catch_rate=35, body_shape="bipedal_large",
        palette={"body": "#48a830", "flower": "#f080a0", "eyes": "#fff"},
    ),
    "zephyrix": Species(
        id="zephyrix", name="Zephyrix", types=["electric"],
        base_hp=50, base_atk=50, base_def=40, base_spatk=65, base_spdef=45, base_speed=80,
        learnset=["thunder_shock", "quick_attack", "thunderbolt", "thunder", "growl"],
        catch_rate=30, body_shape="avian",
        palette={"body": "#f8d030", "wings": "#d8b020", "eyes": "#333"},
    ),
}

STARTERS = ["embark", "aquon", "thornvine"]
WILD_COMMON = ["furmite", "voltik", "duskfang"]
WILD_UNCOMMON = ["embark", "aquon", "thornvine"]
WILD_RARE = ["magmagrin", "tidalisk", "bloomfang", "zephyrix"]


@dataclass
class Creature:
    uid: str
    species_id: str
    nickname: str
    level: int
    current_hp: int
    max_hp: int
    atk: int
    defense: int
    spatk: int
    spdef: int
    speed: int
    moves: list[Move]
    exp: int = 0
    ko: bool = False

    @staticmethod
    def create(species_id: str, level: int, uid: str = "") -> Creature:
        sp = SPECIES[species_id]
        if not uid:
            uid = f"m{random.randint(10000,99999)}"
        moves = []
        for mname in sp.learnset:
            m = MOVES[mname]
            if level >= 1 + sp.learnset.index(mname) * 3:
                moves.append(Move(m.name, m.move_type, m.power, m.accuracy, m.max_pp, m.max_pp, m.effect, m.priority))
            if len(moves) >= 4:
                break
        if not moves:
            moves.append(Move(**{**MOVES["tackle"].__dict__, "pp": MOVES["tackle"].max_pp}))
        hp = sp.calc_stat(sp.base_hp, level, True)
        return Creature(
            uid=uid, species_id=species_id, nickname=sp.name, level=level,
            current_hp=hp, max_hp=hp,
            atk=sp.calc_stat(sp.base_atk, level),
            defense=sp.calc_stat(sp.base_def, level),
            spatk=sp.calc_stat(sp.base_spatk, level),
            spdef=sp.calc_stat(sp.base_spdef, level),
            speed=sp.calc_stat(sp.base_speed, level),
            moves=moves,
        )

    def species(self) -> Species:
        return SPECIES[self.species_id]

    def gain_exp(self, amount: int):
        self.exp += amount
        needed = self.level * 25
        if self.exp >= needed and self.level < 100:
            self.exp -= needed
            self.level_up()

    def level_up(self):
        self.level += 1
        sp = self.species()
        old_max = self.max_hp
        self.max_hp = sp.calc_stat(sp.base_hp, self.level, True)
        self.current_hp += self.max_hp - old_max
        self.atk = sp.calc_stat(sp.base_atk, self.level)
        self.defense = sp.calc_stat(sp.base_def, self.level)
        self.spatk = sp.calc_stat(sp.base_spatk, self.level)
        self.spdef = sp.calc_stat(sp.base_spdef, self.level)
        self.speed = sp.calc_stat(sp.base_speed, self.level)
        for i, mname in enumerate(sp.learnset):
            if self.level >= 1 + i * 3 and mname not in [m.name.lower().replace(" ", "_") for m in self.moves]:
                if len(self.moves) < 4:
                    m = MOVES[mname]
                    self.moves.append(Move(m.name, m.move_type, m.power, m.accuracy, m.max_pp, m.max_pp, m.effect, m.priority))

    def to_dict(self):
        return {
            "uid": self.uid, "species_id": self.species_id, "nickname": self.nickname,
            "level": self.level, "current_hp": self.current_hp, "max_hp": self.max_hp,
            "atk": self.atk, "def": self.defense, "spatk": self.spatk,
            "spdef": self.spdef, "speed": self.speed,
            "moves": [m.to_dict() for m in self.moves],
            "exp": self.exp, "exp_needed": self.level * 25,
            "ko": self.ko,
            "species": self.species().to_dict(),
            "types": self.species().types,
        }
