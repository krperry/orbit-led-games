"""Changes the games' words from a PC and its keys to the Orbit Speak."""
import re


def dots(**keys) -> list:
    """Letters that are a dot in play: z=3 makes "press Z" "press dot 3"."""
    return [rule for letter, dot in keys.items() for rule in (
        (rf"(^|\. ){letter.upper()}\b", rf"\1Dot {dot}"),
        (rf"\b{letter.upper()}\b", f"dot {dot}"))]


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


# For one game only. These come first.
OWN = {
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
    "led-auto-race": SPEED, "led-ski-slalom": SPEED,
    "led-hockey": [*PUSH, *dots(x=3, p=6, q=1)],
    "led-karate": dots(z=3, x=6, c=4, v=1, q=2, e=5),
    "led-soccer": [*PUSH, *dots(x=3, p=6)],
    "led-street-fighting": [
        (r"You can see and hear 12", "You can hear 12"),
        *dots(z=3, x=6, c=4)],
    "led-wrestling": dots(z=3, x=6, c=4),
    "led-football": [
        (r"Hold Shift with an arrow to listen that way without moving\.",
         "To listen without moving, press dot 1 for the row above, dot 4 for "
         "the row below, dot 3 for the left or dot 6 for the right."),
        (r"After every play press S for status",
         "After every play press Select for status"),
        (r"Press S\b", "Press Select"),
        (r"F2 turns the sounds for the rows beside you on or off\.",
         "B turns the sounds for the rows beside you on or off. They need "
         "headphones."),
        (r"F1 or H tells you what to do now\. Press it again for the full "
         r"help in your web browser\.",
         "H tells you what to do now. Press it again for all the help."),
        (r"Settings, in the main menu, has four choices\.",
         "Settings, in the main menu, has two choices."),
        (r"The opening announcement can be on or off\. So can .*", "")],
    "led-baseball": [
        (r"Hold R, or Right Arrow, until your runners stop\.",
         "Press Right Arrow, and your runners go on until they are done."),
        (r"([Hh])old R, or Right Arrow,", r"\1old Right Arrow"),
        (r"([Hh])old R\b", r"\1old Right Arrow"),
        (r"\bHold Right Arrow", "Press Right Arrow"),
        (r"\bhold Right Arrow", "press Right Arrow"),
        (r"F1 or H tells", "F1 tells"),
        (r"Enter is the SCORE key of the handheld\. ", "")],
    "led-basketball": [
        (r"In mono, count the ticks\.", "Without headphones, count the "
         "ticks: low ones before it mean left, and high ones after it mean "
         "right.")],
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
        (r"\bDelete (takes|to)\b", r"C \1"),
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
        (r"you can hear and see the target", "you can hear the target")],
    "led-tank-battle": [
        (r"hold Space and press the arrow toward the enemy\.",
         "press dot 1, 4, 3 or 6 to fire up, down, left or right."),
        (r"Hold Space and press the arrow toward it to fire\.",
         "To fire, press dot 1 for up, dot 4 for down, dot 3 for left or dot "
         "6 for right."),
        (r"Z and X turn you on the spot: Z to the left and X to the right\.",
         "Dots 3 and 6 turn you on the spot: dot 3 to the left and dot 6 to "
         "the right."),
        (r" Sighted players see only a light for that side\.", "")],
    "led-word-arcade": [
        (r"letters light up and sound, one after the other",
         "letters sound, one after the other"),
        (r"F2 repeats the puzzle\. F3 gives a hint, which costs points\. F4 "
         r"says the last message again\. F5 tells the score and the time\. "
         r"F6 spells the letters as Alpha, Bravo, Charlie\. F8 gives up a "
         r"puzzle and tells the answer\.",
         "Space with R repeats the puzzle. Space with F gives a hint, which "
         "costs points. F4 says the last message again. Space with S tells "
         "the score and the time. Space with P spells the letters as Alpha, "
         "Bravo, Charlie. Space with G gives up a puzzle and tells the "
         "answer."),
        (r"Without F keys, hold Control.*", ""),
        (r"\bsee or hear\b", "hear"),
        (r"\bF5\b", "Space with S"), (r"\bF7\b", "Space with N"),
        (r"\bF2\b", "Space with R"), (r"\bF3\b", "Space with F"),
        (r"\bF6\b", "Space with P"), (r"\bF8\b", "Space with G")]}
# For every game.
ALL = [
    # The setting is not in the menu here.
    (r"\s*(The handheld made no sounds, so )?Sounds for blind players, in "
     r"Settings, turns .*? off\.( Then only .*? left\.)?", ""),
    (r"\b(goes up|higher up) in the picture\b", r"\1"),
    (r" Or click with the mouse\.", ""),
    (r" Press (it|F1) again for the full help( in your web browser)?\.",
     r" Press \1 again for how to play."),
    (r"\bEscape or\b|\bor Escape\b", "or Space with Z"),
    (r"\bEscape\b", "Space with Z"),
    (r"\bBackspace\b", "Dot 7"),
    (r"(?<=, )Dot 7|(?<=or )Dot 7|(?<=and )Dot 7", "dot 7"),
    (r"\b[Tt]he Space bar\b", "Space"), (r"\bSpace bar\b", "Space"),
    (r"\bEnter\b", "Select"),
    # What a PC player holds is on after one press, and off after the next.
    # Only an arrow that you walk with is held here too.
    *((rf"\b{old} (Space|dot \d)\b", rf"{new} \1") for old, new in (
        ("Hold", "Press"), ("hold", "press"))),
    (r"\bLet go of Space\b", "Press Space again"),
    (r"\blet go of Space\b", "press Space again"),
    (r"\bLet go\b", "Press it again"), (r"\blet go\b", "press it again")]


class Phrases:
    def __init__(self, folder: str):
        self.rules = [(re.compile(old, re.S), new)
                      for old, new in OWN.get(folder, []) + ALL]

    def __call__(self, text: str) -> str:
        for old, new in self.rules:
            text = old.sub(new, text)
        return text.strip()
