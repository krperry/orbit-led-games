# Orbit LED Games

Twenty handheld-style LED games for the Orbit Speak, played entirely by ear.
There is no picture. They are the same games as in
[LED Games for Windows](https://github.com/krperry/led-games), with the same
rules, practice modes, high scores and sounds. Thirteen of them play like a
handheld of the 1970s or 1980s, and also have newer games.

| Game | What you do |
|---|---|
| Auto Race | Change lanes, brake, and beat the clock |
| Baseball | Pitch, swing, and run the bases |
| Basketball | Get past the defenders and shoot on the bell |
| Bowling | Aim by ear, and let go at the right power |
| Boxing | Step in, score, and guard in a ring |
| Brain Baffler | Eight word and memory games from 1979, and new puzzles |
| Codebreaker | Find the hidden digits from the clues |
| Fencing | Judge the distance and touch first |
| Football | Run past the tacklers |
| Golf | Choose a club, aim, and swing |
| Gravity | Three games of quick reactions |
| Hockey | Win the face-off, skate, and shoot |
| Karate | Tag your opponent and guard in time |
| Ski Slalom | Ski through the gates and around the trees |
| Soccer | Beat the goalkeeper, then keep goal |
| Space Defense | Guard a rescue station |
| Street Fighting | Cross five sectors and tag the challengers |
| Sub Chase | Find a target with sonar |
| Tank Battle | Tag your rivals on a field with walls |
| Wrestling | Control, resist or release on a mat |

## The menu

The first menu lists the games and then **Settings**, which turns the opening
announcements on or off. Any key skips an announcement.

Each game has its own menu after that. All but Baseball and Football have the
same one:

1. **Play** starts the chosen game.
2. **Game type** is original or extended. Original plays like the handheld of
   the past, and extended has the newer games. Fencing, Karate, Street
   Fighting and Wrestling have only newer games, so they do not have this
   line.
3. **Original game**, **Extended game** or **Game** chooses one of that type,
   if there is more than one.
4. **Options** has the options of that type. Practice is there too, for the
   newer games.
5. **High scores**, **Settings** and **Help**.

Every game has Help, with **Learn the sounds** and how to play. In a game's
menu, a letter goes to the next line that starts with it.

## Keys in every game

| Key | What it does |
|---|---|
| Arrows | Move, in menus and in games |
| Select or dot 8 | Choose, start, or go on |
| Space | The main action, such as swing, shoot or send |
| Dot 7 | The last message again, or take back a letter |
| F1, or Space with H | What to do now; press again for how to play |
| Letters | Questions, such as S for the score |
| Space with Z | Stop the game, or go back |

How to play, in each game, tells its other keys. Letters are typed in
uncontracted braille.

In the originals these are different from the Windows games:

| Original | Keys |
|---|---|
| Bowling | Dots 3 and 6 tilt the game to the left and right |
| Boxing | Dot 6 blocks. With two boxers, player 1 has the arrows, Select to punch and dot 8 to block. Player 2 has dots 1, 4, 3 and 6 to move, dot 2 to punch and dot 5 to block |
| Brain Baffler | As in its extended games; Space with N is a new scramble |
| Codebreaker | C takes back all the digits |
| Tank Battle | Dots 1, 4, 3 and 6 fire up, down, left and right |

In Baseball, Football and the extended games these are different:

| Game | Keys |
|---|---|
| Boxing | Dot 3 is a power touch, dot 6 guards, dot 4 steps away, and dot 1 is a feint |
| Brain Baffler | Space with R repeats the puzzle, F gives a hint, S is the score, P spells, and G gives up |
| Fencing | Dot 3 is a long touch, dot 6 defends, dot 4 steps back, and dots 2 and 5 go a zone down or up |
| Football | Dots 1, 4, 3 and 6 listen up, down, left and right; Select is status and next play; B is the rows beside you |
| Golf | Dots 3 and 6 aim in small steps; T is the score card |
| Gravity | Dots 2, 1, 4 and 5 are the four tracks |
| Hockey | Dot 2 pushes the puck, dot 3 changes the aim, and dot 6 takes the puck; with two players, dots 1 and 6 are for the face-off |
| Karate | Dot 3 is a long tag, dot 6 guards, dot 4 steps away, dot 1 is a feint, and dots 2 and 5 are low and high |
| Soccer | Dot 2 pushes the ball, dot 3 changes the aim, and dot 6 takes the ball |
| Street Fighting | Dot 3 is a pulse, dot 6 guards, and dot 4 steps away |
| Tank Battle | Dots 3 and 6 turn on the spot |
| Codebreaker | Numbers are computer braille, low in the cell |
| Wrestling | Dot 6 resists, dot 4 releases, and dot 3 is strong control |

Space and the dots cannot tell a game when you let go of them. So a key that
you hold in the Windows games works with two presses here: the first press
starts it, and the next one stops it. In Bowling, Space starts the power, and
Space again throws. It is the same for:

- the power in Basketball, Bowling, Golf, Hockey and Soccer
- aiming a marker in Sub Chase
- faster and slower, with Up and Down Arrow, in Auto Race and Ski Slalom
- running with Right Arrow in Baseball
- a guard or a block, which may also end by itself

The arrows that you walk with can still be held.

A USB or Bluetooth keyboard works too, with the keys of the Windows games.
There you hold keys as on Windows.

## Left and right

The Orbit Speak has one speaker. Without headphones, many games put low ticks
before a sound that is on the left, and high ticks after one on the right.
More ticks mean farther. With headphones, wired or Bluetooth, sounds come from
their own side. The app changes by itself when you connect them.

## Build

You need:

- The Android SDK. Gradle downloads platform 37 if its license is accepted.
- Java 17 or later, and Python 3.14.
- The Olympus SDK 0.1.0, unzipped beside this folder. It belongs to Orbit
  Research and is not in this repository. If yours is somewhere else, change
  `olympusSdkDir` in `gradle.properties`.

Test, and build both versions:

    python -m unittest discover tests
    .\gradlew testDebugUnitTest assembleDebug assembleRelease

| Version | File in `app/build/outputs/apk` | Application ID |
|---|---|---|
| Debug | `debug/app-debug.apk` | `com.orbit.ledgames.debug` |
| Release | `release/app-release.apk` | `com.orbit.ledgames` |

The code is in the package `com.orbitresearch.ledgames`, but the application
ID has to start with `com.orbit.`, with the dot. The Orbit Speak sends its
keys only to those apps.

They are separate apps, so both can be installed at once. The release version
is signed with the debug key of the PC that built it, which will do for your
own device but not for giving it to other people.

## Install

The Orbit Speak must allow USB debugging. When `adb devices` lists it:

    adb install -r app\build\outputs\apk\release\app-release.apk
    adb shell am start -n com.orbit.ledgames/com.orbitresearch.ledgames.MenuActivity

## How it works

The games are written in Python, and [Chaquopy](https://chaquo.com/chaquopy/)
runs them on the device, unchanged. Around them are:

- `app/src/main/assets/python/games`: the games' own files. Do not edit them
  here.
- `app/src/main/assets/python/stubs`: stands in for pygame, numpy and the
  picture.
- `app/src/main/python/orbit`: `keys.py` turns braille keys into the games'
  keys, `phrases.py` changes PC words to Orbit Speak words, and `runner.py`
  runs a game.
- `app/src/main/java/com/orbitresearch/ledgames`: the menu, speech through the
  Olympus SDK, and the mixer that plays the sounds.

The sounds are made on a PC by the games' own code. After a change in a game,
copy it and make its sounds again:

    python tools/update_games.py C:\repos\led-games led-golf

This needs numpy and ffmpeg. Leave out the last part to do all the games.
`C:\repos\led-games` is the folder that holds each game's own folder.

## License

MIT. See `LICENSE`. It does not cover the Olympus SDK. The word list
of Brain Baffler is ENABLE, which is in the public domain.

These are fan-made games, and are not connected with Mattel or Orbit Research.
