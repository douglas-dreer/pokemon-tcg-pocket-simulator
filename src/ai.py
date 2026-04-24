from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import random
from itertools import combinations
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cards import (
    PokemonCard, PokemonInstance, ItemCard, SupporterCard,
    PokemonToolCard, Energy, EnergyType, Stage, Condition, Attack
)
from gamestate import PlayerState, GameState, Phase
from game import GameLogic


@dataclass
class CardProbability:
    card_name: str
    probability: float
    copies_in_deck: int
    cards_remaining: int


class StrategicAI:
    def __init__(self, player_id: int, game_logic: GameLogic):
        self.player_id = player_id
        self.gl = game_logic
        self.state = game_logic.state
        self.strategy = "balance"
    
    def get_my_state(self) -> PlayerState:
        return self.state.player1 if self.player_id == 1 else self.state.player2
    
    def get_opponent_state(self) -> PlayerState:
        return self.state.player2 if self.player_id == 1 else self.state.player1
    
    def calculate_draw_probability(self, card_name: str, draw_count: int = 1) -> float:
        my_state = self.get_my_state()
        deck = my_state.deck
        
        if not deck:
            return 0.0
        
        matching = sum(1 for c in deck if isinstance(c, PokemonCard) and c.name == card_name)
        
        if matching == 0:
            return 0.0
        
        total = len(deck)
        
        prob = 0.0
        for k in range(1, min(draw_count, matching) + 1):
            combination_prob = (
                (matching * (matching - 1) * (matching - k + 1)) /
                (total * (total - 1) * (total - k + 1))
            ) * k
            prob += combination_prob
        
        return min(1.0, prob)
    
    def get_deck_probabilities(self) -> dict[str, CardProbability]:
        my_state = self.get_my_state()
        deck = my_state.deck
        hand = my_state.hand
        
        if not deck:
            return {}
        
        remaining = len(deck)
        
        name_counts = {}
        for card in deck:
            if isinstance(card, PokemonCard):
                name_counts[card.name] = name_counts.get(card.name, 0) + 1
        
        in_hand_names = {c.name for c in hand if isinstance(c, PokemonCard)}
        
        probabilities = {}
        for name, count in name_counts.items():
            actual_count = max(0, count - (1 if name in in_hand_names else 0))
            if actual_count > 0:
                prob = actual_count / remaining
                probabilities[name] = CardProbability(
                    card_name=name,
                    probability=prob,
                    copies_in_deck=actual_count,
                    cards_remaining=remaining
                )
        
        return probabilities
    
    def get_expected_damage(self, attacker: PokemonInstance, defense: PokemonInstance, attack_idx: int = 0) -> int:
        attack = attacker.card.attacks[attack_idx]
        
        damage = attack.damage
        
        if defense.card.weakness_type in attacker.card.types:
            damage += defense.card.weakness_value
        
        return damage
    
    def can_knockout(self, attacker: PokemonInstance, defense: PokemonInstance) -> bool:
        if not attacker.can_pay(attacker.card.attacks[0].cost):
            return False
        
        damage = self.get_expected_damage(attacker, defense)
        
        return defense.current_hp <= damage
    
    def get_best_attack_target(self) -> Optional[tuple[PokemonInstance, int]]:
        my_state = self.get_my_state()
        opponent = self.get_opponent_state()
        
        if not my_state.active:
            return None
        
        attacker = my_state.active
        
        targets = []
        
        if opponent.active:
            for idx, attack in enumerate(attacker.card.attacks):
                if attacker.can_pay(attack.cost):
                    targets.append((opponent.active, idx))
        
        for benched in opponent.bench:
            for idx, attack in enumerate(attacker.card.attacks):
                if attacker.can_pay(attack.cost):
                    targets.append((benched, idx))
        
        best = None
        best_value = -1
        
        for target, idx in targets:
            damage = self.get_expected_damage(attacker, target, idx)
            
            if target.current_hp <= damage:
                return (target, idx)
            
            value = damage
            if value > best_value:
                best_value = value
                best = (target, idx)
        
        return best
    
    def should_attack(self) -> bool:
        my_state = self.get_my_state()
        
        if not my_state.active:
            return False
        
        attack_target = self.get_best_attack_target()
        
        if attack_target is None:
            return False
        
        return True
    
    def should_play_pokemon(self) -> bool:
        my_state = self.get_my_state()
        
        basic_pokemons = [c for c in my_state.get_pokemon_in_hand() if c.stage == "Basic"]
        
        for pokemon in basic_pokemons:
            if my_state.active is None:
                return True
        
        return False
    
    def should_attach_energy(self, pokemon: Optional[PokemonInstance] = None) -> bool:
        my_state = self.get_my_state()
        
        if pokemon is None:
            if my_state.active:
                pokemon = my_state.active
            elif my_state.bench:
                pokemon = my_state.bench[0]
            else:
                return False
        
        if not my_state.energy_zone:
            return False
        
        max_attack_cost = max(
            len(a.cost) for a in pokemon.card.attacks
        ) if pokemon.card.attacks else 0
        
        current_energy = sum(pokemon.energy.values())
        
        return current_energy < max_attack_cost
    
    def should_retreat(self) -> bool:
        my_state = self.get_my_state()
        
        if not my_state.active:
            return False
        
        if not my_state.bench:
            return False
        
        current = my_state.active
        retreat_cost = current.card.retreat
        
        if retreat_cost == 0:
            return False
        
        if current.can_pay(["Colorless"] * retreat_cost):
            for benched in my_state.bench:
                if benched.current_hp > current.current_hp:
                    return True
        
        return False
    
    def should_evolve(self) -> Optional[tuple[PokemonInstance, PokemonCard]]:
        my_state = self.get_my_state()
        
        if not my_state.active:
            return None
        
        active_pokemon = my_state.active
        
        evolutions_in_hand = [
            c for c in my_state.get_pokemon_in_hand()
            if c.evolve_from == active_pokemon.card.name
        ]
        
        if evolutions_in_hand:
            return (active_pokemon, evolutions_in_hand[0])
        
        for benched in my_state.bench:
            evos = [
                c for c in my_state.get_pokemon_in_hand()
                if c.evolve_from == benched.card.name
            ]
            if evos:
                return (benched, evos[0])
        
        return None
    
    def choose_optimal_action(self) -> str:
        my_state = self.get_my_state()
        
        if self.should_attack():
            return "attack"
        
        if self.should_attach_energy():
            return "attach_energy"
        
        if not my_state.active:
            if self.should_play_pokemon():
                return "play_active"
        
        evolve = self.should_evolve()
        if evolve:
            return "evolve"
        
        if my_state.bench and len(my_state.bench) < 3:
            if self.should_play_pokemon():
                return "play_bench"
        
        if self.should_retreat():
            return "retreat"
        
        return "end_turn"
    
    def get_hand_strength(self) -> float:
        my_state = self.get_my_state()
        
        strength = 0.0
        
        for card in my_state.hand:
            if isinstance(card, PokemonCard):
                if card.stage == "Basic":
                    strength += 10
                elif card.stage == "Stage1":
                    strength += 20
                elif card.stage == "Stage2":
                    strength += 30
                
                if card.is_ex:
                    strength += 10
                if card.is_mega_ex:
                    strength += 20
                
                strength += len(card.attacks) * 5
        
        return strength
    
    def get_win_probability(self) -> float:
        my_state = self.get_my_state()
        opponent = self.get_opponent_state()
        
        my_score = self.state.points_p1 if self.player_id == 1 else self.state.points_p2
        opp_score = self.state.points_p2 if self.player_id == 1 else self.state.points_p1
        
        if my_score >= 3:
            return 1.0
        if opp_score >= 3:
            return 0.0
        
        points_needed = 3 - my_score
        
        damage_capability = 0
        if my_state.active:
            for attack in my_state.active.card.attacks:
                if my_state.active.can_pay(attack.cost):
                    damage_capability = max(damage_capability, attack.damage)
        
        opponent_hp = 0
        if opponent.active:
            opponent_hp = max(opponent_hp, opponent.active.current_hp)
        for benched in opponent.bench:
            opponent_hp = max(opponent_hp, benched.current_hp)
        
        if opponent_hp > 0 and points_needed > 0:
            return 0.5
        
        return 0.5
    
    def make_decision(self) -> dict:
        action = self.choose_optimal_action()
        
        return {
            "action": action,
            "win_probability": self.get_win_probability(),
            "hand_strength": self.get_hand_strength(),
            "deck_probabilities": self.get_deck_probabilities()
        }


class MonteCarloAI(StrategicAI):
    def __init__(self, player_id: int, game_logic: GameLogic, simulations: int = 100):
        super().__init__(player_id, game_logic)
        self.simulations = simulations
    
    def simulate_game(self, initial_state: GameState) -> int:
        original_state = self.state
        
        self.state = initial_state
        
        my_wins = 0
        for _ in range(self.simulations):
            if self._simulate_single_game():
                my_wins += 1
        
        self.state = original_state
        
        return my_wins / self.simulations
    
    def _simulate_single_game(self) -> bool:
        while not self.state.is_game_over():
            if self.state.turn_player == self.player_id:
                action = self.choose_optimal_action()
                
                if action == "attack":
                    pass
                elif action == "end_turn":
                    self.gl.end_turn()
            else:
                self.gl.end_turn()
        
        return self.state.winner == self.player_id