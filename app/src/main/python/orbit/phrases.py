"""Changes the games' words from a PC and its keys to the Orbit Speak."""
import re


def dots(**keys) -> list:
    """Letters that are a dot in play: z=3 makes "press Z" "press dot 3"."""
    return [rule for letter, dot in keys.items() for rule in (
        (rf"(^|\. ){letter.upper()}\b", rf"\1Dot {dot}"),
        (rf"\b{letter.upper()}\b", f"dot {dot}"))]


def swap(key, *phrases) -> list:
    """swap(4, "{} hits") makes "H hits" "Dot 4 hits", for any letter. A
    phrase names the letter itself as {H}. key is a dot, or a key's name."""
    name = f"dot {key}" if isinstance(key, int) else key
    rules = []
    for phrase in phrases:
        before, letter, after = re.split(r"\{(\w)\}", phrase)
        old = (rf"(?<!\w){re.escape(before)}{letter}"
               rf"{re.escape(after)}(?!\w)")

        def new(m, before=before, after=after):
            start = not before and (not m.start() or m.string[
                :m.start()].rstrip().endswith((".", ":")))
            return before + (name[0].upper() + name[1:] if start else name
                             ) + after
        rules.append((old, new))
    return rules


PUSH = [                        # hockey and soccer
    (r"Tap the Space bar to push", "Press dot 2 to push"),
    (r"Press Space to start, then hold it to shoot",
     "Press Space to start. To shoot, press it, and press it again on the "
     "bell"),
    (r"([Tt])o shoot, hold the Space bar and let go\b",
     r"\1o shoot, press Space, and press it again"),
    (r"Hold it to shoot, and let go on the bell",
     "Press Space to shoot, and press it again on the bell"),
    (r"While you hold the Space bar,", "While the power climbs,")]
SPEED = [                       # auto race and ski slalom
    (r"Hold Up Arrow to go faster,? and Down Arrow to brake\.",
     "Press Up Arrow to go faster, and press it again to stop that. Down "
     "Arrow brakes in the same way."),
    (r"Then hold Up Arrow again\.",
     "Then you drive on, if Up Arrow is still on."),
    (r"[Hh]old Down Arrow until you stop", "press Down Arrow to stop"),
    (r"\bHold Up Arrow", "Press Up Arrow"),
    (r"\bhold Up Arrow", "press Up Arrow")]

CORNERS = "Home, End, Page Up and Page Down"
DIAGONAL = (                    # the originals with a team
    rf"or use {CORNERS}\.",
    "or use the dots at the corners of the cell: dot 1 is up and left, dot 4 "
    "up and right, dot 3 down and left, and dot 6 down and right.")
RUN = [
    (r"Hold the arrows to run\. Two arrows together run diagonally\.",
     "Press an arrow to run, and press it again to stop. Another arrow turns "
     "you at once. Dots 1, 4, 3 and 6 run to the corners: up left, up right, "
     "down left and down right."),
    (r"Hold the arrows to run to",
     "Press an arrow to run, and again to stop. Run to"),
    (r"Hold the arrows to run\.",
     "Press an arrow to run, and press it again to stop. Another arrow turns "
     "you at once. Dots 1, 4, 3 and 6 run to the corners: up left, up right, "
     "down left and down right.")]
SHOOT = [                       # the new games with a team
    *RUN,
    (r"To shoot, hold Space\. Notes rise\. Let go at",
     "To shoot, press Space. Notes rise. Press Space again at"),
    (r"To shoot, hold Space\. Notes rise: the shot gets harder\. Let go at",
     "To shoot, press Space. Notes rise: the shot gets harder. Press Space "
     "again at"),
    (r"While you hold it, Up", "While the notes rise, Up"),
    (r"The other one defends with W, A, S and D, reaches with F, and takes "
     r"another defender with Q\.",
     "The other one defends with the dots: 1, 4, 3 and 6 run up, down, left "
     "and right until you press the dot again, dot 2 reaches for the ball, "
     "and dot 5 takes another defender.")]
# The middle fingers and Select pass. Dot 8 is the next team-mate.
TEAM = [
    (r"\bT (passes|starts)\b", r"Select \1"), (r"\bpress T\b", "press Select"),
    (r"\bwith T\b", "with Select"),
    (r"(^|\. )Tab\b", r"\1Dot 8"), (r"\bTab\b", "dot 8")]
NO_FILE = [(r"X saves the game as a P[GD]N file, which other (chess )?"
            r"programs can read\.", "")]

PASS = ("Dot 2 and dot 5 pass too. When two people play, only Select does, "
        "because the dots are for the one who defends. Let go of Left Arrow "
        "before you press Select. Together they are the Speak's own key for "
        "the Home screen.")

# Told on the pages of help, after their first part. The name of a page, or ""
# for every page that is about a kind of game.
NUMBERS = ("Numbers are computer braille here, low in the cell and without a "
           "number sign: 1 is dot 2, 2 is dots 2 3, and 0 is dots 3 5 6.")
BETS = "Dot 3 folds, dot 4 checks or calls, and dot 5 bets or raises."
NOTES = {
    **{folder: {"": NUMBERS} for folder in (
        "led-backgammon", "led-blackjack", "led-bridge", "led-checkers",
        "led-chess", "led-darts", "led-peg-jump", "led-reversi",
        "led-solitaire", "led-spades")},
    "led-cribbage": {"The original cribbage": NUMBERS,
                     "Count the hand": NUMBERS},
    "led-gin-rummy": {"The original gin rummy": NUMBERS,
                      "Find the melds": NUMBERS},
    "led-go-fish": {"Who asked?": NUMBERS},
    "led-war": {"Which card is higher?": NUMBERS},
    "led-poker": {"": NUMBERS, **{page: BETS for page in (
        "Five-card draw", "Seven-card stud", "Texas hold'em")}},
    "led-hockey": {"How to play the extended games":
                   "When two people play, dot 1 is the face-off for Home, "
                   "and dot 6 is the face-off for Visitor."},
    "led-pinball": {
        "": "Dots 1, 2 and 3 are left flippers too, and dots 4, 5 and 6 are "
            "right flippers.",
        "The original game": "Before a shot, dots 1, 2 and 3 choose the "
                             "speed."},
    "led-basketball-advanced": {
        "": PASS, "The original game": "To choose your defense, press dot 1, "
                                       "2 or 3."},
    "led-soccer-advanced": {"": PASS},
    "led-football-advanced": {
        "The original game": "Dots 2 and 5 throw too.",
        "The new games": "Before the snap, press dot 1 for a run, dot 2 for a "
                         "short pass, or dot 3 for a long pass."},
    "led-merlin": {"": "You can also go to a button with the arrows, and "
                       "press it with Space. " + NUMBERS},
}
# What F3 tells, and F4 at its first press, in the order of ASK in keys.py.
ASKED = {
    "led-auto-race": ("the cars", "the score or the laps, and the time"),
    "led-backgammon": ("your men", "the pips"),
    "led-basketball": ("the hoop, or the basket", "the score"),
    "led-basketball-advanced": ("", "the score"),
    "led-blackjack": ("the cards", "your tokens, or your winnings"),
    "led-bowling": ("the pins", "the score"),
    "led-boxing": ("where your opponent is", "the score"),
    "led-brick-bounce": ("your paddle and the ball", "the score"),
    "led-bridge": ("your cards", "the score"),
    "led-checkers": ("whose turn it is", "the last move"),
    "led-chess": ("whose turn it is", "the last move"),
    "led-codebreaker": ("all your guesses", "the attempts"),
    "led-crazy-eights": ("your cards", "the score"),
    "led-cribbage": ("your cards", "the score"),
    "led-darts": ("whose turn it is", "the points"),
    "led-fencing": ("the gap", "the score"),
    "led-football-advanced": ("", "the score and the time"),
    "led-gin-rummy": ("your cards", "the score"),
    "led-go-fish": ("your cards", "the books, or the sets"),
    "led-golf": ("the way to the cup", "the score, or the score card"),
    "led-gravity": ("where everything is", "the score"),
    "led-hearts": ("your cards", "the score"),
    "led-hockey": ("the net", "the score"),
    "led-karate": ("where your opponent is", "the score"),
    "led-lantern": ("what is near", "the score"),
    "led-maze": ("where you are", "the time or the moves"),
    "led-memory-match": ("where you are", "the score"),
    "led-merlin": ("the lights, or where you are", "how the game stands"),
    "led-peg-jump": ("all the lights", "which lights can jump"),
    "led-pinball": ("where the ball is", "the score"),
    "led-poker": ("your cards", "the tokens, or what you have put in"),
    "led-reversi": ("whose turn it is", "the score"),
    "led-ski-slalom": ("what is ahead", "the score or the runs, and the "
                       "time"),
    "led-soccer": ("the goal, or the loose ball", "the score"),
    "led-soccer-advanced": ("", "the score"),
    "led-solitaire": ("all the columns", "what is home"),
    "led-space-defense": ("the attackers", "your energy, or the score in the "
                          "original game"),
    "led-spades": ("your cards", "the score"),
    "led-street-fighting": ("your rivals", "the score"),
    "led-sub-chase": ("the last echo, or the beeps in the original game",
                      "the score"),
    "led-tank-battle": ("your heading, or the enemy in the original game",
                        "the score and the time"),
    "led-tennis": ("where you stand", "the score"),
    "led-war": ("the table, or your cards", "how many cards everybody has"),
    "led-wrestling": ("what you can do now", "the score")}


def asked(folder: str) -> str:
    """The sentence of Help about F3 and F4."""
    where, score = ASKED.get(folder, ("", ""))
    if not score:
        return ""
    return (f"F3 tells {where}. " if where else "") + (
        f"F4 tells {score}, and something else each time you press it again.")


# For one game only. These come first.
OWN = {
    "led-basketball-advanced": [
        DIAGONAL, *SHOOT, *TEAM, *swap("F3", "{C} calls a screen")],
    "led-soccer-advanced": [
        DIAGONAL, *SHOOT, *TEAM, *swap("F3", "{V} changes between")],
    "led-football-advanced": [
        *RUN,
        (r"\bSpace or T throws\b", "Select or Space throws"),
        (r"G and B throw to the top and the bottom one at once\.",
         "Dot 2 throws to the top one at once, and dot 5 to the bottom one. "
         "With two players, press G or B instead."),
        *swap("F3", "{K} kicks", "{K} before", "press {K}"), *TEAM,
        (r"The other one is the safety, with W, A, S and D\.",
         "The other one is the safety, and runs with the dots: 1, 4, 3 and 6 "
         "are up, down, left and right. Press the dot again to stop.")],
    "led-backgammon": [
        (r"Press Home again", "Press Space with dots 1 3 again"),
        (r"\bHome\b(?=,? (twice|pressed twice|again|starts))",
         "Space with dots 1 3"),
        *dots(p=3, c=4, x=6)],
    "led-blackjack": [
        *swap(3, "{P} splits"), *swap(4, "{H} hits"), *swap(5, "{S} stands"),
        *swap(6, "{X} doubles", "{D} doubles")],
    "led-poker": [
        *swap(3, "{F} folds"),
        *swap(4, "{C} calls", "{C} checks", "or {A} to fold",
              "or {A} to call", "{A} is the key CALL"),
        *swap(5, "{B} bets", "{B} raises", "press {B}", "Press {B}")],
    "led-gin-rummy": [
        *swap(3, "{P} passes", "with {M}", "and {M}"),
        *swap(4, "{D} draws", "with {D}", "press {D}", "Press {D}"),
        *swap(5, "{U} takes", "or {U}", "press {C}", "with {C}",
              "{C} without", "and {C}"),
        *swap(6, "{K} knocks", "press {K}", "Press {K}")],
    "led-crazy-eights": [
        *swap(3, "press {P}", "or {P}"), *swap(4, "press {D}", "Press {D}")],
    "led-cribbage": swap(4, "press {G}", "Press {G}"),
    "led-go-fish": dots(d=4, x=6),
    "led-bridge": dots(p=3, x=6),
    "led-solitaire": [
        (r"\band F, for home,", "and dot 5, for home,"),
        *dots(u=3, d=4, f=5, w=6)],
    "led-brick-bounce": [
        (r"or a click", ""),
        (r"and a click", "")],
    "led-checkers": [
        *NO_FILE,
        (r": see the README\.", "."),
        *swap(3, "{U} takes"), *swap(6, "{V} tells")],
    "led-chess": [*NO_FILE, *swap(3, "{U} takes"), *swap(6, "{V} tells")],
    "led-reversi": [
        (r"\bperiod does it", "dots 4 6 do it"),
        *swap(3, "{U} takes back."), *swap(6, "{V} tells")],
    "led-memory-match": [
        (r" The word is in the picture too\.", "")],
    "led-darts": [
        (r"Hold Space for a second or two, and let go\. The light runs, and "
         r"where it stops is your score\. A short press works too: then the "
         r"light runs for one second\.",
         "Press Space. The light runs for one second, and where it stops is "
         "your score."),
        (r"Hold Space(,)? and let go", "Press Space"),
        (r"Or type it: S, D or T for single, double or triple, a number, or "
         r"B for the bull\.",
         "Or press dot 4, 5 or 6 for single, double or triple, and then type "
         "a number, or press dot 3 for the bull.")],
    "led-lantern": [
        (r"The Space bar shoots straight ahead\. Hold it to go on shooting\.",
         "Space shoots straight ahead, again and again. Press it once more "
         "to stop."),
        (r"Hold F to turn toward the nearest target by itself\.",
         "Press F to turn toward the nearest target by itself, and F again "
         "to stop that."),
        (r"\b([Hh])old F\b", lambda m: "Press F" if m[1] == "H"
         else "press F"),
        (r"Left and Right Arrow turn you\. Up Arrow pushes you the way you "
         r"face, and you keep drifting\. Down Arrow brakes\.",
         "Left and Right Arrow turn you until you press the same arrow again. "
         "Dots 3 and 6 turn you a little to the left and right. Up Arrow "
         "pushes you the way you face, and Up Arrow again stops the push, but "
         "you keep drifting. Down Arrow brakes, until you press it again."),
        (r"Short taps turn you a little\.",
         "Dots 3 and 6 turn you a little."),
        (r"hold Up Arrow to fly to them", "press Up Arrow to fly to them"),
        (r"hold Up Arrow to push away",
         "press Up Arrow to push away, and again to stop"),
        (r"A game controller works too\..*", ""),
        (r"If you play by sight,.*", ""), *dots(f="2 or 5")],
    "led-maze": [
        *dots(m=5, h=6),
        (r", by ear and in the picture\.", "."),
        (r"\bHome, pressed twice,", "Space with dots 1 3, pressed twice,"),
        (r"Press Home again", "Press Space with dots 1 3 again")],
    "led-merlin": [
        (r"Minus or T\b", "T"),
        *dots(n=3, m=4, h=5), *swap(6, "{C} is", "{C} plays", "press {C}",
                                    "Press {C}", "Turn, {C}", "or {C}"),
        (r"(^|\. )C: stay", r"\1Dot 6: stay")],
    "led-peg-jump": [
        *swap(3, "{U} takes"), *swap(6, "{K} gives"),
        (r"Home, Page Up, End and Page Down jump across the corners\.",
         "To jump across the corners, hold Space with the dot at that corner "
         "of the cell: dot 1 is up and left, dot 4 up and right, dot 3 down "
         "and left, and dot 6 down and right."),
        (r"with Home, Page Up, End and Page Down,",
         "with Space and dot 1, 4, 3 or 6,")],
    "led-pinball": [
        (r"Hold Space and let go: the longer you hold it, the harder",
         "Press Space, and press it again to shoot: the longer you wait, the "
         "harder"),
        (r"Hold Space and let go to shoot:",
         "Press Space, and press it again to shoot:"),
        (r"Hold Space, and let go to shoot\.",
         "Press Space, and press it again to shoot."),
        (r"Let go to shoot", "Press Space to shoot"),
        (r"^hold the key$", "press twice"),
        (r"\bF(, for freeze,| goes| again)", r"Select\1")],
    "led-tennis": [
        (r"Far side: serve with F\.", "Far side: serve with dot 2."),
        (r" The same place is marked in the picture\.", ""),
        (r"The far side has A, X and D\.",
         "The far side has dots 3, 2 and 1 for left, middle and right."),
        (r"Z hits two lanes to the left, and C two lanes to the right\. X is "
         r"a power shot: (.*?) V is a lob:",
         r"Dot 3 hits two lanes to the left, and dot 6 two lanes to the "
         r"right. Dot 4 is a power shot: \1 Dot 5 is a lob:"),
        (r"The far side runs with A and D, and hits with F and R\.",
         "The far side runs with dots 3 and 1, hits straight with dot 2, and "
         "away with dot 4.")],
    "led-card-table": [
        (r"The game opens in a window of its own and has its own menu\.",
         "The game has its own menu."),
        (r"The window goes away, and the game waits\.", "The game waits."),
        (r"sounds, speech, volumes and the picture\.",
         "sounds, speech and volumes.")],
    "led-boxing": [
        (r"the arrows, Period to punch and Comma to block\. Player 2 uses W, "
         r"A, S and D, F to punch and G to block,",
         "the arrows, Select to punch and dot 8 to block. Player 2 uses dots "
         "1, 4, 3 and 6 for forward, back, left and right, dot 2 to punch "
         "and dot 5 to block,"),
        (r"The keys 1 to 4 tell the score, the places, what both are doing, "
         r"and the time\.",
         "S, L, P and T tell the score, the places, what both are doing, and "
         "the time."),
        (r"Player 1: arrows, Period to punch, Comma to block\. Player 2: W, "
         r"A, S and D, F to punch, G to block\.",
         "Player 1: arrows, Select to punch, dot 8 to block. Player 2: dots "
         "1, 4, 3 and 6 to move, dot 2 to punch, dot 5 to block."),
        (r"X blocks with your left arm, as long as you hold it\.",
         "Dot 6 blocks with your left arm, until you press it again."),
        (r"let go of X, and press it again\.", "press dot 6 to block again."),
        *dots(z=3, x=6, c=4, v=1)],
    "led-fencing": [
        (r"a third of a second, however long you hold the key\.",
         "a third of a second."),
        *dots(z=3, x=6, c=4, q=2, w=5)],
    "led-auto-race": SPEED,
    "led-ski-slalom": [*SPEED, *dots(p="2 or 5")],
    "led-hockey": [
        *PUSH, (r"press F, for fetch,", "press dot 6"),
        *swap(5, "{B} makes", "{B} changes", "Press {B}", "with {B}"),
        *dots(x=3, p=6, f=6, q=1)],
    "led-karate": dots(z=3, x=6, c=4, v=1, q=2, e=5),
    "led-soccer": [
        *PUSH, (r"press F, for fetch,", "press dot 6"),
        *dots(x=3, p=6, f=6)],
    "led-street-fighting": [
        (r"You can see and hear 12", "You can hear 12"),
        *dots(z=3, x=6, c=4)],
    "led-wrestling": dots(z=3, x=6, c=4),
    "led-football": [
        (r"Hold Shift with an arrow to listen that way without moving\.",
         "To listen without moving, press dot 1 for the row above, dot 4 for "
         "the row below, dot 3 for the left or dot 6 for the right."),
        (r"After every play press S for status",
         "After every play press Select or F3 for status"),
        (r"([Pp])ress S\b", r"\1ress Select"),
        (r"\bor C for the score", "or F4 for the score"),
        (r"\bpress C to see", "press F4 to see"),
        *dots(k="2 or 5"),
        (r"R repeats the last message, and so does Grave, the key above Tab"
         r"\.", "Dot 7 repeats the last message."),
        (r"F2 turns the sounds for the rows beside you on or off\.",
         "B turns the sounds for the rows beside you on or off. They need "
         "headphones."),
        (r"F1 or H tells you what to do now\. Press it again for the full "
         r"help in your web browser\.",
         "H tells you what to do now. Press it again for all the help."),
        (r"Settings, in the main menu, has five choices\.",
         "Settings, in the main menu, has three choices."),
        (r"The opening announcement can be on or off\. So can .*?"
         r"(?=Game sounds are)", ""),
        (r"They can be off too\. Turning one .*", "They can be off.")],
    "led-baseball": [
        (r"Hold R, or Right Arrow, until your runners stop\.",
         "Press Right Arrow, and your runners go on until they are done."),
        (r"([Hh])old R, or Right Arrow,", r"\1old Right Arrow"),
        (r"([Hh])old R\b", r"\1old Right Arrow"),
        (r"\bHold Right Arrow", "Press Right Arrow"),
        (r"\bhold Right Arrow", "press Right Arrow"),
        (r"F1 or H tells", "F1 tells"),
        (r"Grave, the key above Tab, says",
         "F3 tells the bases. F4 tells the score, and something else each "
         "time you press it again. Dot 7 says"),
        *swap("dot 2 or 5", "Press {T}", "press {T}", "{T}: pitch"),
        (r"Enter is the SCORE key of the handheld\. ", "")],
    "led-basketball": [
        (r"Hold an arrow to keep moving\.", "Each press is one step."),
        (r"In mono, count the ticks\.", "Without headphones, count the "
         "ticks: low ones before it mean left, and high ones after it mean "
         "right."),
        *dots(r="2 or 5")],
    "led-bowling": [
        (r"Hold A to tilt the game to the left, or D to the right\. A short "
         r"press moves the ball one column\. If you hold the key too long, "
         r"the ball falls into the gutter\.",
         "Press dot 3 to tilt the game to the left, or dot 6 to the right. "
         "Each press moves the ball one column. After too many, the ball "
         "falls into the gutter."),
        (r"First let go of the power on the bell",
         "First stop the power on the bell"),
        (r"([Pp])ress A or D to curve", r"\1ress dot 3 or dot 6 to curve"),
        (r"\b(press|then) A once", r"\1 dot 3 once"),
        (r"([Pp])ress A or D\b", r"\1ress Left or Right Arrow")],
    "led-codebreaker": [
        (r"press Enter or the equals key", "press Enter"),
        (r"\bDelete takes\b", "dot 6 takes"),
        (r"\bDelete to\b", "dot 6 to"),
        (r" ?Grave, the key above Tab, always repeats it\.", ""),
        (r"Home and End go to the first and the last\.",
         "Space with dots 1 3 goes to the first, and Space with dots 4 6 to "
         "the last."),
        (r"Type a guess and press Enter\.",
         "Type a guess in computer braille numbers, low in the cell: 1 is "
         "dot 2, and 0 is dots 3 5 6. Then press Enter."),
        (r"If your screen reader speaks each key, turn that off, or use "
         r"headphones\.", "Use headphones if the other player is near."),
        (r"do not look or listen now", "do not listen now")],
    "led-golf": [
        (r"hold (the )?Space( bar)? until about light 17",
         "press Space, and press it again at about light 17"),
        (r"Let go two lights early", "Stop two lights early"),
        (r"Tab for the score card", "T for the score card"),
        (r"Aim with Left and Right Arrow\. On the short",
         "Aim with Left and Right Arrow, or with dots 3 and 6 for small "
         "steps. On the short")],
    "led-gravity": [
        (r"put your left hand on A, S, D and F, and your right hand on the "
         r"arrows\.", "rest your fingers on dots 2, 1, 4 and 5, and use Left "
         "and Right Arrow for the bins."),
        (r"one key only: A\.", "one key only: dot 2."),
        (r"\bon A and F\b", "on dots 2 and 5"),
        (r"two tracks, A and F,", "two tracks, dots 2 and 5,"),
        (r"\bA, S, D (or|and) F\b", r"dots 2, 1, 4 \1 5"),
        *((rf"\b(on|to|from|track|is) {letter}\b", rf"\1 dot {dot}")
          for letter, dot in zip("ASDF", "2145")),
        *((rf"^{letter}, ", f"Dot {dot}, ")
          for letter, dot in zip("ASDF", "2145"))],
    "led-space-defense": [
        (r"Shift or Up Arrow raises", "Up Arrow raises"),
        (r"Shift raises", "Up Arrow raises")],
    "led-sub-chase": [
        (r"Tap the Space bar to drop a marker right below you\. Or hold it, "
         r"press arrow keys to aim up to 2 steps away, and let go\.",
         "Press Space twice to drop a marker right below you. Between the "
         "two, you can aim up to 2 steps away with the arrow keys."),
        (r"tap the Space bar to drop a marker, or hold it and aim with the "
         r"arrow keys\.",
         "press Space, aim with the arrow keys if you like, and press Space "
         "again to drop a marker."),
        (r"you can hear and see the target", "you can hear the target"),
        (r"[Pp]ress F, for find,", "Press dot 2 or 5"),
        *swap("dot 2 or 5", "press {F}", "Press {F}"),
        *swap("dot 3 or 6", "{T} turns")],
    "led-tank-battle": [
        (r"hold Space and press the arrow toward the enemy\.",
         "press dot 1, 4, 3 or 6 to fire up, down, left or right."),
        (r"Hold Space and press the arrow toward it to fire\.",
         "To fire, press dot 1 for up, dot 4 for down, dot 3 for left or dot "
         "6 for right."),
        (r"Z and X turn you on the spot: Z to the left and X to the right\.",
         "Dots 3 and 6 turn you on the spot: dot 3 to the left and dot 6 to "
         "the right."),
        (r"Turn with Z and X\b", "Turn with dots 3 and 6"),
        (r" Sighted players see only a light for that side\.", "")],
    "led-word-arcade": [
        (r"letters light up and sound, one after the other",
         "letters sound, one after the other"),
        (r", or Grave, the key above Tab,", ""),
        (r"F2 repeats the puzzle\. F3 gives a hint, which costs points\. F4 "
         r"says the last message again\. F5 tells the score and the time\. "
         r"F6 spells the letters as Alpha, Bravo, Charlie\. F8 gives up a "
         r"puzzle and tells the answer\.",
         "Space with R repeats the puzzle. F3 gives a hint, which costs "
         "points. F4 says the last message again. Space with S tells "
         "the score and the time. Space with P spells the letters as Alpha, "
         "Bravo, Charlie. Space with G gives up a puzzle and tells the "
         "answer."),
        (r"Without F keys, hold Control.*", ""),
        (r"\bsee or hear\b", "hear"),
        (r"\bF5\b", "Space with S"), (r"\bF7\b", "Space with N"),
        (r"\bF6\b", "Space with P"), (r"\bF8\b", "Space with G")]}
# For every game.
ALL = [
    (r"\bF1\b", "Space with H"), (r"\bF2\b", "Space with R"),
    (r",? or Grave, the key above Tab,?", ""),
    (r"The number keys", "The numbers"), (r"the number keys", "the numbers"),
    (r"\bPage Up and Page Down\b", "Space with dots 2 3 and Space with dots "
     "5 6"),
    (r"\bPage Down and Page Up\b", "Space with dots 5 6 and Space with dots "
     "2 3"),
    (r"\bDelete\b", "Space with D"), (r"\bTab\b", "Space with T"),
    (r"\bsit at one keyboard\b", "play on one Speak"),
    (r", and see them in the picture\.", "."),
    # The setting is not in the menu here.
    (r"\s*(The handheld made no sounds, so )?Sounds for blind players, in "
     r"Settings, turns .*? off\.( Then only .*? left\.)?", ""),
    (r"\b(goes up|higher up) in the picture\b", r"\1"),
    (r" Or click with the mouse\.", ""),
    (r" Press (it|Space with H) again for the full help( in your web "
     r"browser)?\.",
     r" Press \1 again for how to play."),
    (r"\bEscape or\b|\bor Escape\b", "or Space with Z"),
    (r"\bEscape\b", "Space with Z"),
    (r"\bBackspace\b", "Dot 7"),
    (r"(?<=, )Dot 7|(?<=or )Dot 7|(?<=and )Dot 7", "dot 7"),
    (r"\b[Tt]he Space bar\b", "Space"), (r"\bSpace bar\b", "Space"),
    (r"\bEnter\b", "Select"),
    (r" With an arrow held, it goes that way instead\.", ""),
    # What a PC player holds is on after one press, and off after the next.
    *((rf"\b{old} (Space|dot \d)\b", rf"{new} \1") for old, new in (
        ("Hold", "Press"), ("hold", "press"))),
    (r"\bLet go of Space\b", "Press Space again"),
    (r"\blet go of Space\b", "press Space again"),
    (r"\bLet go\b", "Press it again"), (r"\blet go\b", "press it again")]


class Phrases:
    def __init__(self, folder: str):
        self.notes, self.asked = NOTES.get(folder, {}), asked(folder)
        self.rules = [(re.compile(old, re.S), new)
                      for old, new in OWN.get(folder, []) + ALL]

    def __call__(self, text: str) -> str:
        for old, new in self.rules:
            text = old.sub(new, text)
        return text.strip()

    def add_notes(self, pages: dict) -> None:
        """What a player of the Speak must know, on the pages of help."""
        for page, note in self.notes.items():
            for name in [page] if page else [
                    name for name in pages if name != "About"]:
                if note not in pages[name]:
                    pages[name].insert(1, note)
        for name, lines in pages.items():
            if self.asked and name not in ("About", "Practice guide") \
                    and self.asked not in lines:
                lines.append(self.asked)
