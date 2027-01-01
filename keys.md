# Keys of the Orbit Speak

How the braille keys of the Orbit Speak play the games, and why. The keys are
in `app/src/main/python/orbit/keys.py`. Nothing here is for the Windows games,
and a USB or Bluetooth keyboard keeps the keys of Windows.

**The rule:** anything you do while the game is moving is one press of one
key. Letters stay for typing, and for questions when there is no hurry.

## The biggest changes

| Game | Action | Before | Now |
|---|---|---|---|
| Basketball Advanced, Soccer Advanced | Pass | P, 4 dots | Select, or dot 2 or 5 |
| Basketball Advanced, Soccer Advanced | Next team-mate | Space with T, 5 keys | Dot 8 |
| Football Advanced | Throw to the top or bottom receiver | T, 4 dots, or B, 2 dots | Dot 2 or dot 5 |
| Football, Football Advanced | Kick | K, 2 dots | Dot 2 or 5; F3 in Advanced |
| Basketball | Rebound | R, 4 dots | Dot 2 or dot 5 |
| Baseball | Pitch | P, 4 dots | Dot 2 or dot 5 |
| Sub Chase | Ping | P, 4 dots | Dot 2 or dot 5 |
| Lantern | Turn to a target | F, 3 dots | Dot 2 or dot 5 |
| Hockey | Change the bank shot | B, 2 dots | Dot 5 |

## The keyboard

| Place | Keys |
|---|---|
| Left hand, index to ring finger | Dots 1, 2, 3 |
| Right hand, index to ring finger | Dots 4, 5, 6 |
| Middle | Four arrows in a circle, with Select in the center |
| Below the arrows | Space, with dot 7 on its left and dot 8 on its right |
| Left of dot 7 | F1 at the outside, F2 nearer the center |
| Right of dot 8 | F3 nearer the center, F4 at the outside |

F1 and F2 change the volume, and the Speak tells no app of them. That leaves
15 keys that work with one press. A letter needs up to five dots at
once, and only A is a single dot. With one hand on the arrows, the other hand
can reach only three of the six dots, so a letter such as P, dots 1 2 3 4,
means leaving the arrows.

### What the keys send

| Key | Code | In play |
|---|---|---|
| Dots 1 to 6 | 3001 to 3006 | Actions, which depend on the game |
| Dot 7 | 3007 | Last message again |
| Dot 8 | 3008 | Next team-mate, or the same as Select |
| Space | 3009 | Main action |
| F1, F2 | None | The volume. They never reach a game |
| F3 | 3012 | Where, or an action in the team games |
| F4 | 3013 | The score, then the next question |
| Arrows | 3014 to 3017 | Move |
| Select | 3018 | Choose, start, go on, and pass in the team games |

### Limits to design around

- **No holding.** The notes in `keys.py` say that Space and the dots report
  only a short press. Keep "press to start, press again to stop".
- **Two dots together become a letter**, and Space with a dot becomes a
  command. Never ask for two quick actions on keys that may overlap.
- **Avoid long presses.** Holding F4 opens the audio tutorial, and holding F3
  starts a recording.
- **Avoid these pairs.** Space or dot 7 with F1 or F4 changes the speech rate
  or volume.

## One layout for every action game

| Key | Job |
|---|---|
| Arrows | Move |
| Space | Main action: shoot, swing, fire |
| Dot 2 or dot 5 | Second action: pass, pitch, kick, rebound, ping |
| Dots 3 and 6 | Left and right versions, or the third and fourth action |
| Dots 1 and 4 | Further actions |
| Select | Start or go on; pass in the team games |
| Dot 8 | Next team-mate or target; otherwise the same as Select |
| Dot 7 | Last message again, as now |
| Space with H | Help, as now |
| F3 | Where: the hoop, goal, target or nearest rival; or an action in the team games |
| F4 | The score, and then the next question for each press |

Dots 2 and 5 are both middle fingers. Where both do the same job, you can
work the arrows with either hand and act with the other. Games that already
give dots 2 and 5 different jobs should keep them.

F3 and F4 replace the letter questions during play. The letters still
work.

## Keys that change with the game

The keys of each game are in the tables of `README.md`, and Help in each game
tells them. Some change with what goes on:

- **Select** passes only while you have the ball and play goes on. Before
  that it starts the play, and while the notes of a shot rise it shoots. In
  Football Advanced it snaps the ball, and then throws.
- **Dots 2 and 5** reach for the ball while the computer has it.
- **Dots 1, 2 and 3** choose your defense in the original Basketball Advanced,
  the play in Football Advanced before the snap, and the speed in the original
  Pinball before a shot.
- **Dots 3 and 6** pass and double in Bridge only while you bid.
- **Dot 4** does nothing in Crazy Eights while you name a suit, because D is
  a suit there.

**Two players.** The defender has all six dots, so the one with the ball needs
none: Select passes, dot 8 is the next team-mate, and Space shoots.

Dot 1 alone is A, and dot 2 alone is the number 1, so the card and board games
leave those two alone. Actions that end a game, such as resigning in Chess,
stay letters, so that a slip cannot do it.

## Where it is in the code

- `keys.py` has the keys: `IN_PLAY`, `IN_ORIGINAL`, `KEYS_OF_TWO` and
  `KEYS_OF_TWO_EXTENDED` for a kind of game, `MOMENTS` for what changes with
  the state of the game, and `ASK` for F3 and F4.
- `runner.py` tells `keys.py` the state, keeps the place of F4, and moves over
  the buttons of Merlin.
- `phrases.py` says the new keys in Help.
- `tests/test_new_keys.py` tests them.

## Measured on a real Speak

On January 1, 2027:

- Dots 1 to 8, Space, Select, the arrows, F3 and F4 reach an app. F1 and F2
  do not.
- An arrow with another key sends one code for both: 3200, plus 256 for Up,
  224 for Down, 448 for Right or 512 for Left, plus the dot. Select is 96.
  `apart` in `keys.py` takes them apart.
- With an arrow down, a dot counts when you let go of it, or after about half
  a second. Select counts at once.
- **Left Arrow with Select goes to the Home screen.** The Speak does that, and
  an app cannot stop it.

## Sources

- [Orbit Speak User Guide 0.11][guide]: the places of the keys, and what F3
  and F4 do when held. Later firmware may differ.
- Olympus SDK 0.1.0: `docs/keyboard-input.md` and the constants of
  `OlympusKeyEvent`, for the key codes.
- This project's `keys.py`, `runner.py`, `phrases.py` and the games' own key
  handling, for what each key does now.

[guide]: https://www.orbitresearch.com/wp-content/uploads/2025/02/Orbit-Speak-User-Guide-v0.11.txt
