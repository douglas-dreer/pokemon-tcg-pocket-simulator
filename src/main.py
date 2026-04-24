from __future__ import annotations
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import random
from typing import Optional
import argparse

from cards import (
    PokemonCard, PokemonInstance, ItemCard, SupporterCard,
    PokemonToolCard, Energy, EnergyType, Attack, Condition
)
from gamestate import GameState, PlayerState, Phase
from game import GameLogic
from ai import StrategicAI
from meta import load_all_cards, META_DECKS, create_meta_deck, list_meta_decks


def print_game_state(state: GameState) -> None:
    print(f"\n{'='*60}")
    print(f"TURNO {state.turn_number} - Player {state.turn_player}")
    print(f"{'='*60}")
    
    print(f"\n--- PLAYER 1 (Points: {state.points_p1}) ---")
    p1 = state.player1
    if p1.active:
        print(f"  Active: {p1.active.card.name} [{p1.active.current_hp}/{p1.active.max_hp} HP]")
        energy_str = ", ".join([f"{k}:{v}" for k, v in p1.active.energy.items()])
        if energy_str:
            print(f"    Energy: {energy_str}")
    else:
        print("  Active: None")
    
    if p1.bench:
        print(f"  Bench ({len(p1.bench)}/3):")
        for i, p in enumerate(p1.bench):
            print(f"    {i+1}. {p.card.name} [{p.current_hp}/{p.max_hp} HP]")
    
    print(f"  Hand: {len(p1.hand)} cards")
    print(f"  Deck: {len(p1.deck)} cards")
    print(f"  Energy Zone: {p1.energy_zone}")
    
    print(f"\n--- PLAYER 2 (Points: {state.points_p2}) ---")
    p2 = state.player2
    if p2.active:
        print(f"  Active: {p2.active.card.name} [{p2.active.current_hp}/{p2.active.max_hp} HP]")
    else:
        print("  Active: None")
    
    if p2.bench:
        print(f"  Bench ({len(p2.bench)}/3):")
        for i, p in enumerate(p2.bench):
            print(f"    {i+1}. {p.card.name} [{p.current_hp}/{p.max_hp} HP]")
    
    print(f"  Hand: {len(p2.hand)} cards")
    print(f"  Deck: {len(p2.deck)} cards")
    print(f"  Energy Zone: {p2.energy_zone}")


def run_simple_game(deck1: list, deck2: list, verbose: bool = False) -> int:
    """Simple game runner that ignores complex turn logic"""
    state = GameState()
    
    deck1_copy = list(deck1)
    deck2_copy = list(deck2)
    random.shuffle(deck1_copy)
    random.shuffle(deck2_copy)
    
    state.player1.deck = deck1_copy
    state.player2.deck = deck2_copy
    state.player1.shuffle_deck()
    state.player2.shuffle_deck()
    
    for _ in range(5):
        state.player1.draw_card()
        state.player2.draw_card()
    
    state.turn_player = 1
    
    p1_pokemon = [c for c in state.player1.hand if c.card_type == 'Pokemon']
    p2_pokemon = [c for c in state.player2.hand if c.card_type == 'Pokemon']
    
    if not p1_pokemon or not p2_pokemon:
        return 0
    
    card1 = p1_pokemon[0]
    card2 = p2_pokemon[0]
    
    instance1 = PokemonInstance(card=card1, current_hp=card1.hp, is_ex=card1.is_ex, is_mega_ex=card1.is_mega_ex)
    instance2 = PokemonInstance(card=card2, current_hp=card2.hp, is_ex=card2.is_ex, is_mega_ex=card2.is_mega_ex)
    
    state.player1.active = instance1
    state.player2.active = instance2
    state.player1.hand.remove(card1)
    state.player2.hand.remove(card2)
    
    if verbose:
        print(f"Initial: P1={card1.name} vs P2={card2.name}")
    
    state.turn_number = 1
    
    while not state.is_game_over() and state.turn_number <= 50:
        current = 1 if state.turn_player == 1 else 2
        opponent = 2 if state.turn_player == 1 else 1
        
        my = state.player1 if current == 1 else state.player2
        opp = state.player2 if current == 1 else state.player1
        
        if my.energy_zone and my.active:
            my.active.add_energy(my.energy_zone.pop(0))
        
        atk = my.active.card.attacks[0] if my.active and my.active.card.attacks else None
        
        if atk and opp.active and my.active.can_pay(atk.cost):
            my.active.pay(atk.cost)
            
            damage = atk.damage
            
            if opp.active.card.weakness_type and opp.active.card.weakness_type in my.active.card.types:
                damage += opp.active.card.weakness_value
            
            opp.active.take_damage(damage)
            
            if verbose:
                print(f"T{state.turn_number}: P{current} {my.active.card.name} attacks {atk.name} for {damage}!")
            
            if opp.active.is_knocked_out:
                points = card1.get_points() if current == 1 else card2.get_points()
                if opponent == 1:
                    state.points_p2 += points
                else:
                    state.points_p1 += points
                
                if verbose:
                    print(f"  KNOCKOUT! {opp.active.card.name}")
                
                opp.active = None
                
                if state.is_game_over():
                    break
        
        if not opp.active:
            bench_pokemon = [c for c in opp.hand if c.card_type == 'Pokemon']
            if bench_pokemon:
                new_card = bench_pokemon[0]
                opp.active = PokemonInstance(card=new_card, current_hp=new_card.hp, is_ex=new_card.is_ex)
                opp.hand.remove(new_card)
                if verbose:
                    print(f"  P{opponent} plays {new_card.name} from hand")
        
        if not my.active:
            break
        
        my.energy_zone.append('Colorless')
        
        state.switch_turn()
        
        if verbose:
            print(f"  Scores: P1={state.points_p1} P2={state.points_p2}")
    
    if state.points_p1 >= 3:
        return 1
    elif state.points_p2 >= 3:
        return 2
    elif state.player1.active and state.player1.active.current_hp > 0:
        return 1
    elif state.player2.active and state.player2.active.current_hp > 0:
        return 2
    return 0


def run_simulation(num_games: int = 100, deck1_name: str = "psychic_mewtwo", deck2_name: str = "fire_charizard") -> dict:
    results = {"p1_wins": 0, "p2_wins": 0, "ties": 0}
    
    deck1 = create_meta_deck(deck1_name)
    deck2 = create_meta_deck(deck2_name)
    
    if not deck1 or not deck2:
        print(f"Error: Could not create decks - {deck1_name} or {deck2_name}")
        return results
    
    for i in range(num_games):
        winner = run_simple_game(deck1[:], deck2[:], verbose=False)
        
        if winner == 1:
            results["p1_wins"] += 1
        elif winner == 2:
            results["p2_wins"] += 1
        else:
            results["ties"] += 1
        
        if (i + 1) % 10 == 0:
            print(f"Simulated {i+1}/{num_games} games...")
    
    return results


def main():
    parser = argparse.ArgumentParser(description="Pokemon TCG Pocket Simulator")
    
    parser.add_argument("--simulate", "-s", action="store_true", help="Run game simulation")
    parser.add_argument("--games", "-g", type=int, default=100, help="Number of games to simulate")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--deck1", "-d1", type=str, default="psychic_mewtwo", help="Deck 1 name")
    parser.add_argument("--deck2", "-d2", type=str, default="fire_charizard", help="Deck 2 name")
    parser.add_argument("--matchup", "-m", action="store_true", help="Analyze matchup")
    parser.add_argument("--list-decks", "-l", action="store_true", help="List available meta decks")
    parser.add_argument("--analyze", "-a", type=str, help="Analyze deck performance")
    
    args = parser.parse_args()
    
    if args.list_decks:
        print("Available Meta Decks:")
        print("-" * 40)
        for key, deck_info in META_DECKS.items():
            print(f"{key}: {deck_info['name']}")
            print(f"  Archetype: {deck_info['archetype']}")
            print(f"  Description: {deck_info['description']}")
            print()
        return
    
    if args.matchup or args.simulate:
        print(f"Analyzing matchup: {args.deck1} vs {args.deck2}")
        print(f"Running {args.games} games...")
        
        results = run_simulation(args.games, args.deck1, args.deck2)
        
        print(f"\nResults:")
        print(f"  {args.deck1}: {results['p1_wins']} wins ({results['p1_wins']*100/args.games:.1f}%)")
        print(f"  {args.deck2}: {results['p2_wins']} wins ({results['p2_wins']*100/args.games:.1f}%)")
        print(f"  Ties: {results['ties']}")
        
        return
    
    parser.print_help()


if __name__ == "__main__":
    main()