from __future__ import annotations
from typing import Optional, Literal
from enum import Enum
import random
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


EnergyType = Literal["Grass", "Fire", "Water", "Lightning", "Psychic", "Fighting", "Darkness", "Metal", "Fairy", "Dragon", "Ice", "Normal", "Colorless"]
Stage = Literal["Basic", "Stage1", "Stage2"]
Rarity = Literal["C", "U", "R", "RR", "EX", "MEGA_EX"]
CardType = Literal["Pokemon", "Item", "Supporter", "Stadium", "PokemonTool"]


class Card:
    def __init__(self, card_id: str, name: str):
        self.card_id = card_id
        self.name = name
        self.card_type = "Card"
    
    def to_dict(self) -> dict:
        return {"card_id": self.card_id, "name": self.name, "type": self.card_type}
    
    @property
    def is_pokemon(self) -> bool:
        return hasattr(self, 'hp') and hasattr(self, 'stage')


class Energy:
    def __init__(self, energy_type: EnergyType):
        self.energy_type = energy_type
        self.card_type = "Energy"
    
    def to_dict(self) -> dict:
        return {"type": "Energy", "energy_type": self.energy_type}


class Attack:
    def __init__(self, name: str, cost: list, damage: int, effect: Optional[str] = None):
        self.name = name
        self.cost = cost
        self.damage = damage
        self.effect = effect


class PokemonCard(Card):
    def __init__(self, card_id: str, name: str, hp: int, types: list, stage: Stage, evolve_from: Optional[str], attacks: list,
                 weakness_type: Optional[EnergyType] = None, weakness_value: int = 20, retreat: int = 0,
                 rarity: Rarity = "C", is_ex: bool = False, is_mega_ex: bool = False):
        super().__init__(card_id, name)
        self.hp = hp
        self.types = types
        self.stage = stage
        self.evolve_from = evolve_from
        self.attacks = attacks
        self.weakness_type = weakness_type
        self.weakness_value = weakness_value
        self.retreat = retreat
        self.rarity = rarity
        self.is_ex = is_ex
        self.is_mega_ex = is_mega_ex
        self.card_type = "Pokemon"
    
    def get_points(self) -> int:
        if self.is_mega_ex:
            return 3
        elif self.is_ex:
            return 2
        return 1
    
    def to_dict(self) -> dict:
        return {
            "card_id": self.card_id,
            "name": self.name,
            "hp": self.hp,
            "types": self.types,
            "stage": self.stage,
            "attacks": [{"name": a.name, "cost": a.cost, "damage": a.damage, "effect": a.effect} for a in self.attacks],
            "weakness": {"type": self.weakness_type, "value": self.weakness_value} if self.weakness_type else None,
            "retreat": self.retreat,
            "rarity": self.rarity,
            "is_ex": self.is_ex,
            "is_mega_ex": self.is_mega_ex,
            "points": self.get_points()
        }


class ItemCard(Card):
    def __init__(self, card_id: str, name: str, effect: str = ""):
        super().__init__(card_id, name)
        self.effect = effect
        self.card_type = "Item"
    
    def to_dict(self) -> dict:
        return {**super().to_dict(), "type": "Item", "effect": self.effect}


class SupporterCard(Card):
    def __init__(self, card_id: str, name: str, effect: str = ""):
        super().__init__(card_id, name)
        self.effect = effect
        self.card_type = "Supporter"
    
    def to_dict(self) -> dict:
        return {**super().to_dict(), "type": "Supporter", "effect": self.effect}


class PokemonToolCard(Card):
    def __init__(self, card_id: str, name: str, effect: str = ""):
        super().__init__(card_id, name)
        self.effect = effect
        self.card_type = "PokemonTool"
    
    def to_dict(self) -> dict:
        return {**super().to_dict(), "type": "PokemonTool", "effect": self.effect}
    
    def to_dict(self) -> dict:
        return {**super().to_dict(), "type": "PokemonTool", "effect": self.effect}


class StadiumCard(Card):
    def __init__(self, card_id: str, name: str, effect: str = ""):
        super().__init__(card_id, name)
        self.effect = effect
    
    def to_dict(self) -> dict:
        return {**super().to_dict(), "type": "Stadium", "effect": self.effect}


class Condition(Enum):
    NORMAL = "normal"
    BURNED = "burned"
    POISONED = "poisoned"
    ASLEEP = "asleep"
    CONFUSED = "confused"
    PARALYZED = "paralyzed"


class PokemonInstance:
    def __init__(self, card: PokemonCard, current_hp: int, energy: Optional[dict] = None, 
                 condition: Condition = Condition.NORMAL, damage_tokens: int = 0,
                 tool: Optional[PokemonToolCard] = None, is_ex: bool = False, is_mega_ex: bool = False):
        self.card = card
        self.current_hp = current_hp
        self._energy = energy if energy else {}
        self.condition = condition
        self.damage_tokens = damage_tokens
        self.tool = tool
        self.is_ex = is_ex or card.is_ex
        self.is_mega_ex = is_mega_ex or card.is_mega_ex
    
    @property
    def hp(self) -> int:
        return self.current_hp
    
    @property
    def energy(self) -> dict:
        return self._energy
    
    @property
    def max_hp(self) -> int:
        return self.card.hp
    
    @property
    def is_knocked_out(self) -> bool:
        return self.current_hp <= 0
    
    def add_energy(self, energy_type: EnergyType) -> None:
        self._energy[energy_type] = self._energy.get(energy_type, 0) + 1
    
    def can_pay(self, cost: list) -> bool:
        if not cost:
            return True
        
        total_required = len(cost)
        total_available = sum(self._energy.values())
        
        type_specific = {}
        for et in cost:
            if et == "Colorless":
                continue
            type_specific[et] = type_specific.get(et, 0) + 1
        
        for et, count in type_specific.items():
            if self._energy.get(et, 0) < count:
                return False
        
        needed_colorless = total_required - sum(type_specific.values())
        available_colorless = total_available - sum(type_specific.values())
        
        return available_colorless >= needed_colorless
    
    def pay(self, cost: list) -> bool:
        if not self.can_pay(cost):
            return False
        
        type_specific = {}
        for et in cost:
            if et == "Colorless":
                continue
            type_specific[et] = type_specific.get(et, 0) + 1
        
        for et, count in type_specific.items():
            self._energy[et] -= count
        
        needed_colorless = len(cost) - sum(type_specific.values())
        if needed_colorless > 0:
            for et in list(self._energy.keys()):
                if needed_colorless <= 0:
                    break
                if et == "Colorless":
                    continue
                use = min(self._energy[et], needed_colorless)
                self._energy[et] -= use
                needed_colorless -= use
        
        colorless_energy = self._energy.get("Colorless", 0) - needed_colorless
        self._energy["Colorless"] = max(0, colorless_energy)
        
        return True
    
    def take_damage(self, damage: int) -> None:
        self.current_hp -= damage
    
    def heal(self, amount: int) -> None:
        self.current_hp = min(self.max_hp, self.current_hp + amount)
    
    def apply_condition(self, condition: Condition) -> None:
        if self.condition == Condition.NORMAL:
            self.condition = condition
    
    def remove_condition(self) -> None:
        self.condition = Condition.NORMAL
    
    def to_dict(self) -> dict:
        return {
            "name": self.card.name,
            "hp": self.current_hp,
            "max_hp": self.max_hp,
            "energy": dict(self._energy),
            "condition": self.condition.value,
            "damage_tokens": self.damage_tokens,
            "tool": self.tool.name if self.tool else None,
            "is_ex": self.is_ex,
            "is_mega_ex": self.is_mega_ex,
            "stage": self.card.stage
        }