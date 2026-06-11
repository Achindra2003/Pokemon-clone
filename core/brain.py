from __future__ import annotations

import json
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import MessagesState


BATTLE_SYSTEM = """You are a skilled creature battle AI. Choose the best move for your creature.

Rules:
- Super effective moves deal 2x damage
- Not very effective moves deal 0.5x damage
- Pick the move that will be most effective against the opponent's type
- If no type advantage, pick your strongest move
- If HP is low, consider defensive moves if available

Respond with ONLY a number: the index of the move (0, 1, 2, or 3)."""


class BattleBrain:
    def __init__(self, llm: BaseChatModel | None = None):
        self.llm = llm

    async def choose_move(self, my_creature: dict, opponent_party: list[dict], my_moves: list[dict]) -> int:
        if not self.llm:
            return self._rule_based(my_creature, opponent_party[0] if opponent_party else {}, my_moves)
        try:
            prompt = self._build_prompt(my_creature, opponent_party[0] if opponent_party else {}, my_moves)
            result = await self.llm.ainvoke([
                SystemMessage(content=BATTLE_SYSTEM),
                HumanMessage(content=prompt),
            ])
            content = result.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
            idx = int(content.strip())
            if 0 <= idx < len(my_moves):
                return idx
            return 0
        except Exception:
            return self._rule_based(my_creature, opponent_party[0] if opponent_party else {}, my_moves)

    def _rule_based(self, my_creature: dict, opponent: dict, moves: list[dict]) -> int:
        from pokemon.core.creatures import get_effectiveness
        best_idx = 0
        best_score = -1
        opponent_types = opponent.get("types", ["normal"])
        for i, m in enumerate(moves):
            if m.get("pp", 1) <= 0:
                continue
            score = m.get("power", 0)
            for ot in opponent_types:
                score *= get_effectiveness(m.get("type", "normal"), ot)
            if m.get("priority", 0) > 0:
                score += 20
            if score > best_score:
                best_score = score
                best_idx = i
        return best_idx

    def _build_prompt(self, my_creature: dict, opponent: dict, moves: list[dict]) -> str:
        opp_types = ", ".join(opponent.get("types", ["normal"]))
        move_list = "\n".join(f"  [{i}] {m['name']} ({m['type']}, Power:{m.get('power',0)}, PP:{m.get('pp',0)})" for i, m in enumerate(moves))
        return (
            f"Your creature: {my_creature.get('nickname','?')} (HP:{my_creature.get('current_hp','?')}/{my_creature.get('max_hp','?')})\n"
            f"Opponent: {opponent.get('nickname','?')} Type: {opp_types}\n"
            f"Moves:\n{move_list}\n\nWhich move? Respond with only the number."
        )
