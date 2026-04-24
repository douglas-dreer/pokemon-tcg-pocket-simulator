from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
import random
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cards import (
    PokemonCard, PokemonInstance, ItemCard, SupporterCard, 
    PokemonToolCard, Energy, EnergyType, Condition
)


class Phase(Enum):
    DRAW = "draw"
    ENERGY_ATTACH = "energy_attach"
    MAIN = "main"
    ATTACK = "attack"
    END = "end"


@dataclass
class PlayerState:
    deck: list[PokemonCard | ItemCard | SupporterCard | PokemonToolCard] = field(default_factory=list)
    hand: list[PokemonCard | ItemCard | SupporterCard | PokemonToolCard] = field(default_factory=list)
    discard_pile: list[PokemonCard | ItemCard | SupporterCard | PokemonToolCard] = field(default_factory=list)
    active: Optional[PokemonInstance] = None
    bench: list[PokemonInstance] = field(default_factory=list)
    energy_zone: list[EnergyType] = field(default_factory=list)
    supporter_used_this_turn: bool = False
    stadium: Optional[str] = None
    
    def draw_card(self) -> Optional[PokemonCard | ItemCard | SupporterCard | PokemonToolCard]:
        if not self.deck:
            return None
        card = self.deck.pop(0)
        self.hand.append(card)
        return card
    
    def shuffle_deck(self) -> None:
        random.shuffle(self.deck)
    
    def has_basic_in_hand(self) -> bool:
        for card in self.hand:
            if isinstance(card, PokemonCard) and card.stage == "Basic":
                return True
        return False
    
    def get_pokemon_in_hand(self) -> list[PokemonCard]:
        return [c for c in self.hand if isinstance(c, PokemonCard)]
    
    def get_items_in_hand(self) -> list[ItemCard]:
        return [c for c in self.hand if isinstance(c, ItemCard)]
    
    def get_supporters_in_hand(self) -> list[SupporterCard]:
        return [c for c in self.hand if isinstance(c, SupporterCard)]
    
    def get_pokemon_tools_in_hand(self) -> list[PokemonToolCard]:
        return [c for c in self.hand if isinstance(c, PokemonToolCard)]
    
    def can_evolve(self, pokemon_instance: PokemonInstance) -> bool:
        return len(self.bench) < 3
    
    def get_evolutions_for(self, pokemon: PokemonCard) -> list[PokemonCard]:
        return []


@dataclass
class GameState:
    player1: PlayerState = field(default_factory=PlayerState)
    player2: PlayerState = field(default_factory=PlayerState)
    turn_player: int = 1
    turn_number: int = 1
    phase: Phase = Phase.DRAW
    points_p1: int = 0
    points_p2: int = 0
    winner: Optional[int] = None
    log: list[str] = field(default_factory=list)
    
    def current_player(self) -> PlayerState:
        return self.player1 if self.turn_player == 1 else self.player2
    
    def opponent_player(self) -> PlayerState:
        return self.player2 if self.turn_player == 1 else self.player1
    
    def current_points(self) -> int:
        return self.points_p1 if self.turn_player == 1 else self.points_p2
    
    def opponent_points(self) -> int:
        return self.points_p2 if self.turn_player == 1 else self.points_p1
    
    def add_log(self, message: str) -> None:
        self.log.append(message)
    
    def is_game_over(self) -> bool:
        return self.points_p1 >= 3 or self.points_p2 >= 3
    
    def switch_turn(self) -> None:
        self.turn_player = 2 if self.turn_player == 1 else 1
        if self.turn_player == 1:
            self.turn_number += 1
        self.phase = Phase.DRAW
        self.current_player().supporter_used_this_turn = False
    
    def get_hand_probabilities(self) -> dict[str, float]:
        remaining_cards = len(self.current_player().deck)
        if remaining_cards == 0:
            return {}
        
        probabilities = {}
        player = self.current_player()
        
        type_counts = {}
        for card in player.deck:
            if isinstance(card, PokemonCard):
                type_counts[card.name] = type_counts.get(card.name, 0) + 1
        
        for name, count in type_counts.items():
            probabilities[name] = count / remaining_cards
        
        return probabilities
    
    def get_draw_probability(self, card_name: str, turns_ahead: int = 0) -> float:
        player = self.current_player()
        remaining = len(player.deck)
        
        if remaining == 0:
            return 0.0
        
        count = sum(1 for c in player.deck if isinstance(c, PokemonCard) and c.name == card_name)
        
        if remaining == 0:
            return 0.0
        
        prob = count / remaining
        
        for _ in range(turns_ahead):
            if remaining > 0:
                remaining -= 1
        
        return prob