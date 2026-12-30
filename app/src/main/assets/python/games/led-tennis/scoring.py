"""Who wins a point, a game and a set. Sides are 0 (near) and 1 (far)."""

POINTS = ("love", "15", "30", "40")


class Tennis:
    """Games to 4 points and a set to so many games, both with a lead of two.

    With a tie-break, a set at 6 to 6 (or 3 to 3) is decided by one game to 7
    points. The side that serves changes after each game, and in a tie-break
    after the first point and then after every two.
    """

    def __init__(self, games: int = 6, tiebreak: bool = False) -> None:
        self.needed, self.tiebreak = games, tiebreak
        self.points, self.games = [0, 0], [0, 0]
        self.server, self.winner = 0, None
        self.opened = 0                  # who began to serve the tie-break

    @property
    def breaking(self) -> bool:
        return self.tiebreak and self.games == [self.needed] * 2

    @property
    def odd(self) -> bool:
        """Is this served from the left?"""
        return sum(self.points) % 2 == 1

    def point(self, side: int) -> str:
        """Count a point. Says what was won: point, game or match."""
        self.points[side] += 1
        mine, its = self.points[side], self.points[1 - side]
        if mine < (7 if self.breaking else 4) or mine - its < 2:
            if self.breaking and sum(self.points) % 2:
                self.server = 1 - self.server
            return "point"
        decided = self.breaking
        self.games[side] += 1
        self.points = [0, 0]
        self.server = 1 - (self.opened if decided else self.server)
        if self.breaking:
            self.opened = self.server
        mine, its = self.games[side], self.games[1 - side]
        if decided or mine >= self.needed and mine - its >= 2:
            self.winner = side
            return "match"
        return "game"

    def words(self, names) -> str:
        """The points, the near side first."""
        a, b = self.points
        if self.breaking:
            return f"Tie-break, {a} to {b}."
        if a >= 3 and b >= 3:
            if a == b:
                return "Deuce."
            who = names[int(b > a)]
            return "Your advantage." if who == "You" \
                else f"Advantage {who}."
        if a == b:
            return f"{POINTS[a].capitalize()} all."
        return f"{POINTS[a].capitalize()} to {POINTS[b]}."

    def games_words(self, names) -> str:
        return ", ".join(f"{name} {count}" for name, count in zip(
            names, self.games)) + " games."

    def digits(self) -> tuple[str, str]:
        """What the old display shows for the points."""
        a, b = self.points
        if a >= 3 and b >= 3:
            return ("dU", "dU") if a == b else (
                ("Ad", "40") if a > b else ("40", "Ad"))
        return tuple("Lo" if p == 0 else POINTS[p] for p in (a, b))

    def game_digits(self) -> tuple[str, str]:
        a, b = self.games
        if a >= 6 and b >= 6 or a + b > 10 and abs(a - b) < 2:
            return ("dU", "dU") if a == b else (
                ("Ad", " 5") if a > b else (" 5", "Ad"))
        return f"{a:>2}", f"{b:>2}"


class Race:
    """The first with so many points wins, with a lead of two or without.
    The serve changes after every so many points.
    """

    def __init__(self, target: int, lead: int = 2, serves: int = 2) -> None:
        self.target, self.lead, self.serves = target, lead, serves
        self.points, self.server, self.winner = [0, 0], 0, None

    @property
    def odd(self) -> bool:
        return sum(self.points) % 2 == 1

    def point(self, side: int) -> str:
        self.points[side] += 1
        mine, its = self.points[side], self.points[1 - side]
        total = sum(self.points)
        if mine >= self.target and mine - its >= self.lead:
            self.winner = side
            return "match"
        late = self.lead > 1 and total >= 2 * (self.target - 1)
        if late or total % self.serves == 0:     # at 10 to 10 every point
            self.server = 1 - self.server
        return "point"

    def words(self, names) -> str:
        return "{} to {}.".format(*self.points)

    def games_words(self, names) -> str:
        return f"The first with {self.target} points wins" + (
            ", with a lead of two." if self.lead > 1 else ".")

    def digits(self) -> tuple[str, str]:
        return f"{self.points[0]:>2}", f"{self.points[1]:>2}"
