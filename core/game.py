from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

from pokemon.core.creatures import Creature, SPECIES, STARTERS, get_effectiveness
from pokemon.core.map_data import (
    WORLD_MAP, MAP_W, MAP_H, TILE_INFO, TILE_TALL_GRASS,
    WALKABLE, SPAWN_POINT, ZONE_MAP, ENCOUNTER_TABLE, NPCS, GYM_LEADERS,
)


@dataclass
class Player:
    x: int = SPAWN_POINT[0]
    y: int = SPAWN_POINT[1]
    facing: str = "down"
    party: list[Creature] = field(default_factory=list)
    items: dict[str, int] = field(default_factory=lambda: {"pokeball": 10, "potion": 5})
    badges: list[str] = field(default_factory=list)
    money: int = 1000
    chosen_starter: bool = False

    def active_creature(self) -> Creature | None:
        for c in self.party:
            if not c.ko:
                return c
        return None

    def to_dict(self):
        return {
            "x": self.x, "y": self.y, "facing": self.facing,
            "party": [c.to_dict() for c in self.party],
            "items": self.items, "badges": self.badges,
            "money": self.money, "chosen_starter": self.chosen_starter,
            "active": self.active_creature().to_dict() if self.active_creature() else None,
        }


@dataclass
class GameState:
    player: Player = field(default_factory=Player)
    scene: str = "overworld"
    battle: dict[str, Any] | None = None
    dialogue: dict[str, Any] | None = None
    message: str = ""
    flags: set[str] = field(default_factory=set)
    tick: int = 0

    def to_dict(self):
        return {
            "player": self.player.to_dict(),
            "scene": self.scene,
            "battle": self.battle,
            "dialogue": self.dialogue,
            "message": self.message,
            "tick": self.tick,
            "tileMap": [row[:] for row in WORLD_MAP],
        }


class Game:
    def __init__(self):
        self.state = GameState()
        self._brain = None

    def get_tile(self, x: int, y: int) -> int:
        if 0 <= x < MAP_W and 0 <= y < MAP_H:
            return WORLD_MAP[y][x]
        return 0

    def move_player(self, direction: str) -> dict:
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[direction]
        self.state.player.facing = direction
        nx, ny = self.state.player.x + dx, self.state.player.y + dy
        tile = self.get_tile(nx, ny)

        if tile not in WALKABLE:
            return self._render("Can't go that way.")

        self.state.player.x = nx
        self.state.player.y = ny
        self.state.tick += 1

        for npc in NPCS:
            if npc["x"] == nx and npc["y"] == ny:
                self.state.dialogue = {"speaker": npc["name"], "lines": npc["dialogue"], "idx": 0}
                self.state.scene = "dialogue"
                return self._render()

        for gl in GYM_LEADERS:
            if gl["x"] == nx and gl["y"] == ny and gl["badge"] not in self.state.player.badges:
                return self._start_gym_battle(gl)

        tile_info = TILE_INFO.get(tile, {})
        label = tile_info.get("label", "")

        if tile == TILE_TALL_GRASS and random.random() < 0.18:
            return self._start_wild_encounter(nx, ny)

        if label == "heal":
            self._heal_party()
            return self._render("Your creatures have been healed!")

        if label == "lab" and not self.state.player.chosen_starter:
            self.state.scene = "starter_select"
            return self._render("Choose your first Aethermon!")

        return self._render()

    def _start_wild_encounter(self, x: int, y: int) -> dict:
        zone = ZONE_MAP.get((x, y), "route_west")
        table = ENCOUNTER_TABLE.get(zone, ENCOUNTER_TABLE["route_west"])
        species_id = random.choices(list(table.keys()), weights=list(table.values()))[0]
        level = random.randint(3, 8)
        wild = Creature.create(species_id, level)
        active = self.state.player.active_creature()
        if not active:
            return self._render("All your creatures are KO!")
        self.state.scene = "battle"
        self.state.battle = {
            "type": "wild",
            "enemy": wild.to_dict(),
            "enemy_current_hp": wild.current_hp,
            "player_current_hp": active.current_hp,
            "turn": 0,
            "log": [f"A wild {wild.nickname} (Lv.{wild.level}) appeared!"],
            "phase": "player_turn",
            "can_catch": True,
            "can_run": True,
        }
        return self._render()

    def _start_gym_battle(self, leader: dict) -> dict:
        team = [Creature.create(m["species"], m["level"]) for m in leader["team"]]
        active = self.state.player.active_creature()
        if not active:
            return self._render("All your creatures are KO!")
        enemy = team[0]
        self.state.scene = "battle"
        self.state.battle = {
            "type": "gym",
            "leader_name": leader["name"],
            "leader_title": leader["title"],
            "enemy_team": [c.to_dict() for c in team],
            "enemy": enemy.to_dict(),
            "enemy_current_hp": enemy.current_hp,
            "player_current_hp": active.current_hp,
            "turn": 0,
            "log": [f'{leader["name"]}: "Show me what you\'ve got!"'],
            "phase": "player_turn",
            "can_catch": False,
            "can_run": False,
        }
        self.state.flags.add(f"gym_battle_{leader['name']}")
        return self._render()

    def battle_action(self, action: str, move_idx: int = 0, species_choice: str = "") -> dict:
        if action == "starter_pick" and species_choice in STARTERS:
            starter = Creature.create(species_choice, 5)
            self.state.player.party.append(starter)
            self.state.player.chosen_starter = True
            self.state.scene = "overworld"
            self.state.battle = None
            return self._render(f"You chose {starter.nickname}! Take good care of it!")

        if self.state.scene != "battle" or not self.state.battle:
            return self._render()

        b = self.state.battle
        player = self.state.player
        active = player.active_creature()
        if not active:
            self._end_battle("lost")
            return self._render()

        if action == "run":
            if b["can_run"] and random.random() < 0.7:
                self._end_battle("ran")
                return self._render("Got away safely!")
            elif b["can_run"]:
                b["log"].append("Couldn't escape!")
            else:
                b["log"].append("Can't run from a trainer!")
                return self._render()

        if action == "catch":
            if not b["can_catch"]:
                b["log"].append("Can't catch a trainer's creature!")
                return self._render()
            if player.items.get("pokeball", 0) <= 0:
                b["log"].append("No pokeballs left!")
                return self._render()
            player.items["pokeball"] -= 1
            enemy_dict = b["enemy"]
            catch_rate = SPECIES[enemy_dict["species_id"]].catch_rate
            hp_factor = 1 - (b["enemy_current_hp"] / enemy_dict["max_hp"])
            catch_chance = min(0.95, (catch_rate / 255) * (1 + hp_factor * 2))
            if random.random() < catch_chance:
                caught = Creature.create(enemy_dict["species_id"], enemy_dict["level"])
                if len(player.party) < 6:
                    player.party.append(caught)
                    b["log"].append(f"Caught {caught.nickname}!")
                else:
                    b["log"].append(f"Caught {caught.nickname}! Party full, stored.")
                self._end_battle("caught")
                return self._render(f"Gotcha! {caught.nickname} was caught!")
            else:
                b["log"].append("Oh no! It broke free!")
                b["phase"] = "enemy_turn"
                return self._process_enemy_turn(active)

        if action == "switch":
            idx = move_idx
            if 0 <= idx < len(player.party) and not player.party[idx].ko and idx != player.party.index(active):
                player.party.insert(player.party.index(active), player.party.pop(idx))
                active = player.active_creature()
                b["player_current_hp"] = active.current_hp
                b["log"].append(f"Go, {active.nickname}!")
                b["phase"] = "enemy_turn"
                return self._process_enemy_turn(active)

        if action == "attack" and 0 <= move_idx < len(active.moves):
            move = active.moves[move_idx]
            if move.pp <= 0:
                b["log"].append("No PP left for that move!")
                return self._render()
            return self._process_turn(active, move_idx)

        return self._render()

    def _process_turn(self, player_creature: Creature, move_idx: int):
        b = self.state.battle
        move = player_creature.moves[move_idx]
        move.pp -= 1

        enemy_dict = b["enemy"]
        enemy_speed = enemy_dict["speed"]
        enemy_moves = enemy_dict["moves"]

        enemy_move_idx = random.randint(0, len(enemy_moves) - 1)
        if self._brain:
            try:
                enemy_move_idx = self._brain._rule_based(enemy_dict, player_creature.to_dict(), enemy_moves)
            except Exception:
                pass

        player_first = player_creature.speed >= enemy_speed or move.priority > 0

        log = []
        if player_first:
            log += self._apply_move(player_creature, move, enemy_dict, "player", b)
            if b["enemy_current_hp"] <= 0:
                log.append(f"Wild {enemy_dict['nickname']} fainted!" if b["type"] == "wild" else f"{enemy_dict['nickname']} fainted!")
                exp_gain = enemy_dict["level"] * 8
                player_creature.gain_exp(exp_gain)
                log.append(f"{player_creature.nickname} gained {exp_gain} EXP!")
                if b["type"] == "gym":
                    next_idx = len([e for e in b.get("enemy_team", []) if e["ko"]])
                    if next_idx < len(b["enemy_team"]):
                        next_enemy_dict = b["enemy_team"][next_idx]
                        next_creature = Creature.create(next_enemy_dict["species_id"], next_enemy_dict["level"])
                        b["enemy"] = next_creature.to_dict()
                        b["enemy_current_hp"] = next_creature.current_hp
                        log.append(f"Leader sends out {next_creature.nickname}!")
                        b["log"] += log
                        b["phase"] = "player_turn"
                        b["turn"] += 1
                        return self._render()
                    else:
                        for gl in GYM_LEADERS:
                            if gl["badge"] not in player.badges:
                                player.badges.append(gl["badge"])
                                log.append(f"Received {gl['badge']}!")
                                log.append(gl["dialogue_win"])
                                break
                self._end_battle("won")
                b["log"] += log
                return self._render()
            enemy_move = enemy_moves[enemy_move_idx % len(enemy_moves)]
            log += self._apply_enemy_move(enemy_dict, enemy_move, player_creature, b)
        else:
            enemy_move = enemy_moves[enemy_move_idx % len(enemy_moves)]
            log += self._apply_enemy_move(enemy_dict, enemy_move, player_creature, b)
            if b["player_current_hp"] <= 0:
                player_creature.current_hp = 0
                player_creature.ko = True
                log.append(f"{player_creature.nickname} fainted!")
                next_active = player.active_creature()
                if next_active:
                    b["player_current_hp"] = next_active.current_hp
                    b["log"] += log + [f"Go, {next_active.nickname}!"]
                    b["phase"] = "player_turn"
                    b["turn"] += 1
                    return self._render()
                else:
                    self._end_battle("lost")
                    b["log"] += log
                    return self._render("You blacked out!")
            log += self._apply_move(player_creature, move, enemy_dict, "player", b)

        b["log"] += log
        b["phase"] = "player_turn"
        b["turn"] += 1
        return self._render()

    def _apply_move(self, attacker: Creature, move, target_dict: dict, who: str, b: dict) -> list[str]:
        log = []
        name = attacker.nickname
        target_name = target_dict["nickname"]
        log.append(f"{name} used {move.name}!")

        if move.effect == "heal_half":
            heal = attacker.max_hp // 2
            attacker.current_hp = min(attacker.max_hp, attacker.current_hp + heal)
            if who == "player":
                b["player_current_hp"] = attacker.current_hp
            log.append(f"{name} recovered HP!")
            return log

        if random.randint(1, 100) > move.accuracy:
            log.append(f"{name}'s attack missed!")
            return log

        if move.power == 0:
            if move.effect == "atk_down":
                log.append(f"{target_name}'s Attack fell!")
            elif move.effect == "def_down":
                log.append(f"{target_name}'s Defense fell!")
            return log

        atk_stat = attacker.spatk if move.move_type != "normal" else attacker.atk
        def_stat = target_dict.get("spdef", target_dict.get("def", 50)) if move.move_type != "normal" else target_dict.get("def", 50)

        level = attacker.level
        damage = int(((2 * level / 5 + 2) * move.power * atk_stat / def_stat) / 50 + 2)

        eff = 1.0
        for t in target_dict.get("types", []):
            e = get_effectiveness(move.move_type, t)
            eff *= e
        if eff > 1:
            log.append("It's super effective!")
        elif eff < 1 and eff > 0:
            log.append("It's not very effective...")

        damage = int(damage * eff * random.uniform(0.85, 1.0))
        damage = max(1, damage)

        if who == "player":
            b["enemy_current_hp"] = max(0, b["enemy_current_hp"] - damage)
        else:
            b["player_current_hp"] = max(0, b["player_current_hp"] - damage)
            attacker_ref = self.state.player.active_creature()
            if attacker_ref:
                attacker_ref.current_hp = b["player_current_hp"]

        log.append(f"Dealt {damage} damage!")
        return log

    def _apply_enemy_move(self, enemy_dict: dict, enemy_move_dict: dict, player_creature: Creature, b: dict) -> list[str]:
        log = []
        name = enemy_dict["nickname"]
        log.append(f"Enemy {name} used {enemy_move_dict['name']}!")

        if enemy_move_dict.get("effect") == "heal_half":
            b["enemy_current_hp"] = min(enemy_dict["max_hp"], b["enemy_current_hp"] + enemy_dict["max_hp"] // 2)
            log.append(f"{name} recovered HP!")
            return log

        if random.randint(1, 100) > enemy_move_dict["accuracy"]:
            log.append(f"{name}'s attack missed!")
            return log

        if enemy_move_dict["power"] == 0:
            return log

        atk_stat = enemy_dict.get("spatk", 50) if enemy_move_dict["type"] != "normal" else enemy_dict.get("atk", 50)
        def_stat = player_creature.spdef if enemy_move_dict["type"] != "normal" else player_creature.defense

        level = enemy_dict["level"]
        damage = int(((2 * level / 5 + 2) * enemy_move_dict["power"] * atk_stat / def_stat) / 50 + 2)

        eff = 1.0
        for t in player_creature.species().types:
            e = get_effectiveness(enemy_move_dict["type"], t)
            eff *= e
        if eff > 1:
            log.append("It's super effective!")
        elif eff < 1 and eff > 0:
            log.append("It's not very effective...")

        damage = int(damage * eff * random.uniform(0.85, 1.0))
        damage = max(1, damage)

        b["player_current_hp"] = max(0, b["player_current_hp"] - damage)
        player_creature.current_hp = b["player_current_hp"]

        log.append(f"Dealt {damage} damage!")
        return log

    def _process_enemy_turn(self, player_creature: Creature):
        b = self.state.battle
        enemy_dict = b["enemy"]
        enemy_moves = enemy_dict["moves"]
        enemy_move_idx = random.randint(0, len(enemy_moves) - 1)
        enemy_move = enemy_moves[enemy_move_idx % len(enemy_moves)]
        log = self._apply_enemy_move(enemy_dict, enemy_move, player_creature, b)
        b["log"] += log
        if b["player_current_hp"] <= 0:
            player_creature.current_hp = 0
            player_creature.ko = True
            b["log"].append(f"{player_creature.nickname} fainted!")
            next_active = self.state.player.active_creature()
            if next_active:
                b["player_current_hp"] = next_active.current_hp
                b["log"].append(f"Go, {next_active.nickname}!")
            else:
                self._end_battle("lost")
                return self._render("You blacked out!")
        b["phase"] = "player_turn"
        b["turn"] += 1
        return self._render()

    def _end_battle(self, result: str):
        self.state.scene = "overworld"
        self.state.battle = None
        for c in self.state.player.party:
            c.current_hp = min(c.max_hp, c.current_hp)
            if c.current_hp > 0:
                c.ko = False

    def _heal_party(self):
        for c in self.state.player.party:
            c.current_hp = c.max_hp
            c.ko = False
            for m in c.moves:
                m.pp = m.max_pp

    def advance_dialogue(self) -> dict:
        d = self.state.dialogue
        if not d:
            self.state.scene = "overworld"
            return self._render()
        d["idx"] += 1
        if d["idx"] >= len(d["lines"]):
            self.state.dialogue = None
            self.state.scene = "overworld"
        return self._render()

    def use_item(self, item: str, target_idx: int = 0) -> dict:
        p = self.state.player
        if p.items.get(item, 0) <= 0:
            return self._render("No items left!")
        if item == "potion" and 0 <= target_idx < len(p.party):
            target = p.party[target_idx]
            if target.ko or target.current_hp >= target.max_hp:
                return self._render("Can't use that now.")
            p.items["potion"] -= 1
            heal = target.max_hp // 3
            target.current_hp = min(target.max_hp, target.current_hp + heal)
            return self._render(f"{target.nickname} recovered {heal} HP!")
        return self._render()

    def _render(self, message: str = "") -> dict:
        self.state.message = message
        return self.state.to_dict()
