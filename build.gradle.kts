plugins {
    id("com.android.application") version "9.5.0" apply false
    // The SDK needs a newer Kotlin than the one built into the Android plugin.
    id("org.jetbrains.kotlin.android") version "2.4.21" apply false
    // Runs the games, which are written in Python.
    id("com.chaquo.python") version "17.2.0" apply false
}
