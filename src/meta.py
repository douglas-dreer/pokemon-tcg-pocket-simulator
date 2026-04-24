from typing import Optional
from dataclasses import dataclass
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game import create_card_from_json
import json
import os


def load_cards_from_set(set_code: str) -> list:
    cards_file = f".opencode/cards/{set_code}.json"
    
    if not os.path.exists(cards_file):
        return []
    
    with open(cards_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return [create_card_from_json(card) for card in data]


def load_all_cards() -> list:
    sets = ["A1", "A1a", "A2", "A2a", "A2b", "A3", "A3a", "A3b", "A4", "A4a", "A4b", "B1", "B1a", "B2", "B2a", "B2b"]
    
    all_cards = []
    for set_code in sets:
        cards = load_cards_from_set(set_code)
        all_cards.extend(cards)
    
    return all_cards


META_DECKS = {
    "psychic_mewtwo": {
        "name": "Mewtwo ex Psychic Tempo",
        "archetype": "Psychic Tempo",
        "description": "Deck centered around Mewtwo ex with strong Psychic attacks",
        "cards": [
            "Mewtwo ex", "Mewtwo ex",      # 2 Basic
            "Mewtwo", "Mewtwo",          # 2 Basic
            "Mew", "Mew",              # 2 Basic
            "Gengar", "Gengar",        # 2 Stage2
            "Haunter", "Haunter",      # 2 Stage1  
            "Gastly", "Gastly",        # 2 Basic
            "Mewtwo ex", "Mewtwo",     # +1 each copy 
            "Mew",
            "Gengar", "Haunter", "Gastly", "Mew", "Mewtwo",
            "Gengar"
        ]
    },
    "fire_charizard": {
        "name": "Charizard ex Fire Aggro", 
        "archetype": "Fire Aggro",
        "description": "Aggressive Fire deck with Charizard ex",
        "cards": [
            "Charizard ex", "Charizard ex",
            "Charizard ex", "Charmander",  # Need MORE basic
            "Charmander", "Charmander",
            "Charmander", "Vulpix",     # More fire basics
            "Vulpix", "Vulpix",
            "Charmeleon", "Charizard",   # Stage 1s
            "Charmeleon", "Charizard",
            "Ninetales",              # Evolves from Vulpix
            "Ninetales",
            "Moltres ex", "Flareon",   # EX basics
            "Moltres ex", "Flareon",
            "Charmander", "Charizard", "Charmeleon"
        ]
    },
    "lightning_pikachu": {
        "name": "Pikachu ex Lightning",
        "archetype": "Lightning Rally",
        "description": "Pikachu ex with bench synergy",
        "cards": [
            "Pikachu ex", "Pikachu ex",
            "Pikachu", "Pikachu",
            "Raichu", "Raichu",
            "Pichu", "Pichu",
            "Electrode ex", "Electrode ex",
            "Voltorb", "Voltorb",
            "Jolteon ex", "Jolteon ex",
            "Pikachu ex", "Electrode",
            "Raichu", "Pikachu",
            "Electrode ex", "Electrode"
        ]
    },
    "grass_venusaur": {
        "name": "Venusaur ex Grass Control",
        "archetype": "Grass Control",
        "description": "Venusaur ex with healing and grass attackers",
        "cards": [
            "Venusaur ex", "Venusaur ex",
            "Bulbasaur", "Bulbasaur",
            "Ivysaur", "Ivysaur",
            "Venusaur", "Venusaur", 
            "Vileplume ex", "Vileplume ex",
            "Oddish", "Oddish",
            "Gloom", "Gloom",
            "Venusaur ex", "Ivysaur",
            "Bulbasaur", "Gloom"
        ]
    },
    "water_blastoise": {
        "name": "Blastoise ex Water Stall",
        "archetype": "Water Stall",
        "description": "Blastoise ex with water synergy",
        "cards": [
            "Blastoise ex", "Blastoise ex",
            "Squirtle", "Squirtle",
            "Wartortle", "Wartortle",
            "Blastoise", "Blastoise",
            "Lapras ex", "Lapras ex",
            "Poliwag", "Poliwag",
            "Poliwhirl", "Poliwhirl",
            "Blastoise ex", "Squirtle",
            "Wartortle"
        ]
    },
    "fighting_hitmonlee": {
        "name": "Hitmonlee Fighting",
        "archetype": "Fighting Beatdown",
        "description": "Fighting deck with strong attackers",
        "cards": [
            "Hitmonlee ex", "Hitmonlee ex",
            "Hitmonchan ex", "Hitmonchan ex",
            "Machamp ex", "Machamp ex",
            "Machop", "Machop",
            "Machoke", "Machoke",
            "Machamp", "Machamp",
            "Geodude", "Geodude",
            "Graveler", "Graveler",
            "Hitmonlee ex", "Machoke",
            "Machop"
        ]
    },
    "darkness_gengar": {
        "name": "Gengar ex Darkness",
        "archetype": "Darkness Control", 
        "description": "Gengar ex with card discard",
        "cards": [
            "Gengar ex", "Gengar ex",
            "Gengar", "Gengar",
            "Haunter", "Haunter",
            "Gastly", "Gastly",
            "Mewtwo ex", "Mewtwo ex",
            "Gengar ex", "Gengar",
            "Haunter", "Gastly",
            "Mewtwo ex", "Mewtwo",
            "Gengar", "Haunter"
        ]
    }
}


def get_deck_from_definition(cards: list, deck_def: dict) -> list:
    deck = []
    
    pokemon_cards = [c for c in cards if hasattr(c, 'card_type') and c.card_type == "Pokemon"]
    
    name_to_cards = {}
    for c in pokemon_cards:
        if c.name not in name_to_cards:
            name_to_cards[c.name] = []
        name_to_cards[c.name].append(c)
    
    used_cards = set()
    for card_name in deck_def["cards"]:
        if card_name in name_to_cards:
            for c in name_to_cards[card_name]:
                if c not in used_cards:
                    deck.append(c)
                    used_cards.add(c)
                    break
    
    return deck[:20]


def create_meta_deck(deck_key: str) -> Optional[list]:
    all_cards = load_all_cards()
    
    if deck_key not in META_DECKS:
        return None
    
    deck_def = META_DECKS[deck_key]
    
    return get_deck_from_definition(all_cards, deck_def)


def list_meta_decks() -> list:
    return list(META_DECKS.keys())