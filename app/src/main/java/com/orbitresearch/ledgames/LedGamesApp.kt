package com.orbitresearch.ledgames

import android.content.Context
import com.orbit.olympus_sdk.OlympusApplication

/** A screen that the exit keys leave, instead of closing the whole app. */
interface Leavable {
    fun leave()
}

class LedGamesApp : OlympusApplication() {
    private val settings by lazy { getSharedPreferences("settings", Context.MODE_PRIVATE) }

    var openingAnnouncements: Boolean
        get() = settings.getBoolean("opening_announcements", true)
        set(value) = settings.edit().putBoolean("opening_announcements", value).apply()

    override fun onCreate() {
        super.onCreate()
        // May run on a binder thread.
        setApplicationExitHook {
            val screen = currentActivity
            if (screen is Leavable) {
                screen.runOnUiThread { screen.leave() }
                true
            } else {
                false
            }
        }
    }
}
