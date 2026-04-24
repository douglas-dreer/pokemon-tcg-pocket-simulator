from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
import random
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cards import (
    PokemonCard, PokemonInstance, ItemCard, SupporterCard,
    PokemonToolCard, Energy, EnergyType, Stage, Condition, Attack
)
from gamestate import PlayerState, GameState, Phase


class GameLogic:
    def __init__(self, state: GameState):
        self.state = state
    
    def start_game(self, deck1: list, deck2: list) -> None:
        self.state.player1.deck = list(deck1)
        self.state.player2.deck = list(deck2)
        self.state.player1.shuffle_deck()
        self.state.player2.shuffle_deck()
        
        for _ in range(5):
            self.state.player1.draw_card()
            self.state.player2.draw_card()
        
        self.state.turn_player = random.choice([1, 2])
        
        self.state.add_log(f"Game started! Player {self.state.turn_player} goes first")
    
    def start_turn(self) -> None:
        player = self.state.current_player()
        
        if self.state.turn_number > 1:
            self._apply_turn_effects(player)
        
        self.state.phase = Phase.DRAW
        self._draw_phase()
    
    def _draw_phase(self) -> bool:
        player = self.state.current_player()
        
        if self.state.turn_number > 1:
            card = player.draw_card()
            if card:
                self.state.add_log(f"Player drew {card.name}")
        else:
            self.state.add_log(f"Player {self.state.turn_player} goes first - no draw")
        
        self.state.phase = Phase.ENERGY_ATTACH
        return True
    
    def _energy_phase(self) -> bool:
        player = self.state.current_player()
        
        if self.state.turn_number > 1:
            energy = player.energy_zone.pop(0) if player.energy_zone else None
            if energy:
                self.state.add_log(f"Energy Zone generated {energy}")
        
        self.state.phase = Phase.MAIN
        return True
    
    def attach_energy(self, pokemon: PokemonInstance, energy_type: EnergyType) -> bool:
        player = self.state.current_player()
        
        if energy_type not in player.energy_zone:
            return False
        
        player.energy_zone.remove(energy_type)
        pokemon.add_energy(energy_type)
        self.state.add_log(f"Attached {energy_type} to {pokemon.card.name}")
        return True
    
    def play_item(self, item: ItemCard) -> bool:
        player = self.state.current_player()
        
        if item not in player.hand:
            return False
        
        player.hand.remove(item)
        player.discard_pile.append(item)
        self.state.add_log(f"Player used {item.name}")
        return True
    
    def play_supporter(self, supporter: SupporterCard) -> bool:
        player = self.state.current_player()
        
        if self.state.turn_number == 1:
            self.state.add_log("Cannot use Supporter on first turn")
            return False
        
        if player.supporter_used_this_turn:
            self.state.add_log("Supporter already used this turn")
            return False
        
        if supporter not in player.hand:
            return False
        
        player.hand.remove(supporter)
        player.discard_pile.append(supporter)
        player.supporter_used_this_turn = True
        self.state.add_log(f"Player used {supporter.name}")
        return True
    
    def play_pokemon_tool(self, tool: PokemonToolCard, pokemon: PokemonInstance) -> bool:
        player = self.state.current_player()
        
        if tool not in player.hand:
            return False
        
        if pokemon.tool is not None:
            return False
        
        player.hand.remove(tool)
        pokemon.tool = tool
        self.state.add_log(f"Attached {tool.name} to {pokemon.card.name}")
        return True
    
    def play_pokemon(self, card: PokemonCard, to_bench: bool = True) -> bool:
        player = self.state.current_player()
        
        if card not in player.hand:
            return False
        
        if to_bench and len(player.bench) >= 3:
            return False
        
        if not to_bench and player.active is not None:
            return False
        
        if card.stage != "Basic":
            can_evolve = False
            if to_bench and player.active:
                can_evolve = card.evolve_from == player.active.card.name
            elif not to_bench and player.active:
                can_evolve = card.evolve_from == player.active.card.name
            
            if not can_evolve:
                return False
        
        instance = PokemonInstance(
            card=card,
            current_hp=card.hp,
            is_ex=card.is_ex,
            is_mega_ex=card.is_mega_ex
        )
        
        player.hand.remove(card)
        
        if to_bench:
            player.bench.append(instance)
            self.state.add_log(f"Played {card.name} to bench")
        else:
            player.active = instance
            self.state.add_log(f"Played {card.name} as active")
        
        return True
    
    def evolve_pokemon(self, pokemon: PokemonInstance, evolution: PokemonCard) -> bool:
        player = self.state.current_player()
        
        if evolution not in player.hand:
            return False
        
        if evolution.evolve_from != pokemon.card.name:
            return False
        
        if evolution.stage == "Stage1" and pokemon.card.stage != "Basic":
            return False
        if evolution.stage == "Stage2" and pokemon.card.stage != "Stage1":
            return False
        
        player.hand.remove(evolution)
        
        new_instance = PokemonInstance(
            card=evolution,
            current_hp=evolution.hp,
            is_ex=evolution.is_ex,
            is_mega_ex=evolution.is_mega_ex
        )
        new_instance._energy = dict(pokemon._energy)
        new_instance.condition = pokemon.condition
        
        if pokemon == player.active:
            player.active = new_instance
        else:
            idx = player.bench.index(pokemon)
            player.bench[idx] = new_instance
        
        player.discard_pile.append(pokemon.card)
        self.state.add_log(f"Evolved {pokemon.card.name} into {evolution.name}")
        
        return True
    
    def retreat(self, new_pokemon: PokemonInstance) -> bool:
        player = self.state.current_player()
        
        if player.active is None:
            return False
        
        retreat_cost = player.active.card.retreat
        
        if not player.active.can_pay(["Colorless"] * retreat_cost):
            return False
        
        player.active.pay(["Colorless"] * retreat_cost)
        
        if new_pokemon not in player.bench:
            return False
        
        old_active = player.active
        player.bench.remove(new_pokemon)
        player.active = new_pokemon
        player.bench.append(old_active)
        
        self.state.add_log(f"Retreated {old_active.card.name} for {new_pokemon.card.name}")
        return True
    
    def attack(self, attacker: PokemonInstance, defense: PokemonInstance, attack_idx: int = 0) -> bool:
        attack = attacker.card.attacks[attack_idx]
        
        total_cost = attack.cost
        if not attacker.can_pay(total_cost):
            self.state.add_log(f"Not enough energy for {attack.name}")
            return False
        
        attacker.pay(total_cost)
        
        damage = attack.damage
        
        if defense.card.weakness_type in attacker.card.types:
            damage += defense.card.weakness_value
            self.state.add_log(f"Weakness! +{defense.card.weakness_value} damage")
        
        defense.take_damage(damage)
        
        self.state.add_log(f"{attacker.card.name} attacks with {attack.name} for {damage} damage!")
        
        if defense.is_knocked_out():
            self._handle_knockout(defense, attacker)
        
        self.state.phase = Phase.ATTACK
        return True
    
    def _handle_knockout(self, knocked: PokemonInstance, attacker: PokemonInstance) -> None:
        opponent = self.state.opponent_player()
        player = self.state.current_player()
        
        points = knocked.card.get_points()
        
        if self.state.turn_player == 1:
            self.state.points_p1 += points
        else:
            self.state.points_p2 += points
        
        self.state.add_log(f"KNOCKOUT! {knocked.card.name} defeated - {points} point(s)!")
        
        if knocked in opponent.bench:
            opponent.bench.remove(knocked)
            opponent.discard_pile.append(knocked.card)
        
        if knocked == opponent.active:
            opponent.active = None
            if opponent.bench:
                self.state.add_log(f"{opponent.bench[0].card.name} is now the active Pokemon!")
        
        if self.state.is_game_over():
            self.state.winner = self.state.turn_player
            self.state.add_log(f"GAME OVER! Player {self.state.winner} WINS!")
    
    def _apply_turn_effects(self, player: PlayerState) -> None:
        for pokemon in [player.active] + player.bench:
            if pokemon is None:
                continue
            
            if pokemon.condition == Condition.BURNED:
                pokemon.take_damage(1)
                self.state.add_log(f"{pokemon.card.name} burns for 1 damage")
            
            elif pokemon.condition == Condition.POISONED:
                poison_damage = 1 + pokemon.damage_tokens
                pokemon.take_damage(poison_damage)
                self.state.add_log(f"{pokemon.card.name} poisoned for {poison_damage} damage")
    
    def end_turn(self) -> None:
        self.state.add_log(f"Turn {self.state.turn_number} ended")
        self.state.switch_turn()
        self.start_turn()


def create_card_from_json(data: dict) -> PokemonCard | ItemCard | SupporterCard | PokemonToolCard:
    card_type = data.get("type", "Pokemon")
    
    if card_type == "Pokemon" or "stage" in data:
        attacks = []
        if "attacks" in data:
            for atk in data["attacks"]:
                if "cost" not in atk or "name" not in atk:
                    continue
                dmg_str = str(atk.get("damage", "0"))
                dmg_str_cleaned = dmg_str.replace("×", "").replace("+", "").split("/")[0]
                try:
                    damage = int(dmg_str_cleaned)
                except ValueError:
                    damage = 0
                
                attacks.append(Attack(
                    name=atk["name"],
                    cost=atk["cost"],
                    damage=damage,
                    effect=atk.get("effect")
                ))
        
        return PokemonCard(
            card_id=data["id"],
            name=data["name"],
            hp=data.get("hp", 100),
            types=data.get("types", ["Colorless"]),
            stage=data.get("stage", "Basic"),
            evolve_from=data.get("evolveFrom"),
            attacks=attacks,
            weakness_type=data.get("weaknesses", [{}])[0].get("type") if data.get("weaknesses") else None,
            weakness_value=int(data.get("weaknesses", [{}])[0].get("value", 20).replace("+", "")) if data.get("weaknesses") else 20,
            retreat=data.get("retreat", 0),
            rarity=data.get("rarity", "C"),
            is_ex=data.get("rarity") == "EX",
            is_mega_ex=data.get("rarity") == "MEGA_EX"
        )
    
    elif card_type == "Item":
        return ItemCard(
            card_id=data["id"],
            name=data["name"],
            effect=data.get("effect", "")
        )
    
    elif card_type == "Supporter":
        return SupporterCard(
            card_id=data["id"],
            name=data["name"],
            effect=data.get("effect", "")
        )
    
    elif card_type == "PokemonTool":
        return PokemonToolCard(
            card_id=data["id"],
            name=data["name"],
            effect=data.get("effect", "")
        )
    
    else:
        return PokemonCard(
            card_id=data["id"],
            name=data["name"],
            hp=100,
            types=["Colorless"],
            stage="Basic",
            evolve_from=None,
            attacks=[]
        )