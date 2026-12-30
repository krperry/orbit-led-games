package com.orbitresearch.ledgames

import android.content.Intent
import android.os.Bundle
import com.orbit.olympus_sdk.OlympusActivity
import com.orbit.olympus_sdk.interfaces.OnStateChangeListener
import com.orbit.olympus_sdk.widgets.Button
import com.orbit.olympus_sdk.widgets.CheckBox
import com.orbit.olympus_sdk.widgets.Control
import com.orbit.olympus_sdk.widgets.Dialog
import com.orbit.olympus_sdk.widgets.ItemModel
import com.orbit.olympus_sdk.widgets.ListBox

/** The games and their folders, in the order of the menu. */
val GAMES = listOf(
    "Auto Race" to "led-auto-race",
    "Backgammon" to "led-backgammon",
    "Baseball" to "led-baseball",
    "Basketball" to "led-basketball",
    "Basketball Advanced" to "led-basketball-advanced",
    "Blackjack" to "led-blackjack",
    "Bowling" to "led-bowling",
    "Boxing" to "led-boxing",
    "Brain Baffler" to "led-word-arcade",
    "Brick Bounce" to "led-brick-bounce",
    "Bridge" to "led-bridge",
    "Card Table" to "led-card-table",
    "Checkers" to "led-checkers",
    "Chess" to "led-chess",
    "Codebreaker" to "led-codebreaker",
    "Crazy Eights" to "led-crazy-eights",
    "Cribbage" to "led-cribbage",
    "Darts" to "led-darts",
    "Fencing" to "led-fencing",
    "Football" to "led-football",
    "Football Advanced" to "led-football-advanced",
    "Gin Rummy" to "led-gin-rummy",
    "Go Fish" to "led-go-fish",
    "Golf" to "led-golf",
    "Gravity" to "led-gravity",
    "Hearts" to "led-hearts",
    "Hockey" to "led-hockey",
    "Karate" to "led-karate",
    "Lantern" to "led-lantern",
    "Maze" to "led-maze",
    "Memory Match" to "led-memory-match",
    "Merlin" to "led-merlin",
    "Peg Jump" to "led-peg-jump",
    "Pinball" to "led-pinball",
    "Poker" to "led-poker",
    "Reversi" to "led-reversi",
    "Ski Slalom" to "led-ski-slalom",
    "Soccer" to "led-soccer",
    "Soccer Advanced" to "led-soccer-advanced",
    "Solitaire" to "led-solitaire",
    "Space Defense" to "led-space-defense",
    "Spades" to "led-spades",
    "Street Fighting" to "led-street-fighting",
    "Sub Chase" to "led-sub-chase",
    "Tank Battle" to "led-tank-battle",
    "Tennis" to "led-tennis",
    "War" to "led-war",
    "Wrestling" to "led-wrestling",
)

class MenuActivity : OlympusActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val items = GAMES.map { (name, folder) ->
            ItemModel(name) {
                startActivity(
                    Intent(this, GameActivity::class.java)
                        .putExtra(GameActivity.FOLDER, folder),
                )
            }
        } + ItemModel(getString(R.string.settings)) { openSettings() }
        addFocusableWidget(ListBox(getString(R.string.app_name), items.toMutableList()) { item ->
            runOnUiThread { item.data() }
        })
    }

    private fun openSettings() {
        val app = application as LedGamesApp
        val announcements = CheckBox(getString(R.string.opening_announcements))
        announcements.setChecked(app.openingAnnouncements)
        announcements.setOnStateChangeListener(object : OnStateChangeListener {
            override fun onStateChanged(widget: Control, isChecked: Boolean) {
                app.openingAnnouncements = isChecked
            }
        })
        showDialog(
            Dialog.Builder()
                .addControl(announcements)
                .addControl(Button(getString(R.string.close)) { closeDialog() })
                .build(getString(R.string.settings)),
        )
    }
}
