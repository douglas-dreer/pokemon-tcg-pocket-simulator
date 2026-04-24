# Pokemon TCG Pocket Simulator

A high-precision simulator for Pokemon TCG Pocket battles with AI strategy and Monte Carlo simulations.

## Features

- **Game Mechanics**: Complete implementation of Pokemon TCG Pocket rules
  - 20 card decks (max 2 copies)
  - Energy Zone (1 energy per turn)
  - 5 card hand, 3 bench Pokemon, 3 points to win
  - Supporter (1 per turn), Item (unlimited), Pokemon Tool (1 per Pokemon)
  - Weakness: +20 damage (not x4)

- **Strategic AI**: AI that only knows its own strategy and card probabilities
  - Calculates draw probabilities
  - Evaluates attack effectiveness
  - Makes decisions based on expected value

- **Monte Carlo Simulations**: Run thousands of games to analyze deck performance

- **Meta Decks**: Pre-built strong decks from the current meta

## Structure

```
src/
├── cards.py        - Card definitions (Pokemon, Item, Supporter, Tool)
├── gamestate.py    - Game state management
├── game.py        - Game logic and actions
├── ai.py          - Strategic AI with probabilities
├── meta.py        - Meta decks and card loading
└── main.py        - CLI interface
```

## Usage

### List available meta decks:
```bash
python -m src.main --list-decks
```

### Simulate a match:
```bash
python -m src.main --simulate --deck1 psychic_mewtwo --deck2 fire_charizard --games 100
```

### Analyze a matchup:
```bash
python -m src.main --matchup --deck1 lightning_pikachu --deck2 grass_venusaur --games 500
```

### Analyze deck performance:
```bash
python -m src.main --analyze fire_charizard --games 200
```

## AI Strategy

The AI makes decisions based on:

1. **Hand Strength**: Evaluates cards in hand
2. **Deck Probabilities**: Calculates probability of drawing specific cards
3. **Attack Calculation**: Evaluates if attack can knockout opponent
4. **Win Probability**: Estimates win chance based on current state
5. **Expected Value**: Chooses actions with highest EV

The AI does NOT know:
- Opponent's hand (only visible cards)
- Shuffled cards in deck (only probabilities)

## Meta Decks

- `psychic_mewtwo` - Mewtwo ex Psychic Tempo
- `fire_charizard` - Charizard ex Fire Aggro
- `lightning_pikachu` - Pikachu ex Lightning Rally
- `grass_venusaur` - Venusaur ex Grass Control
- `water_blastoise` - Blastoise ex Water Stall
- `fighting_hitmonlee` - Hitmonlee Fighting Beatdown
- `darkness_gengar` - Gengar ex Darkness Control