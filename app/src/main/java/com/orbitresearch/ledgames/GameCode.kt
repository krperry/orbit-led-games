package com.orbitresearch.ledgames

import android.content.Context
import java.io.File

/** The games that can be played at Card Table, which brings no copies. */
private val AT_THE_TABLE = listOf(
    "led-blackjack", "led-bridge", "led-crazy-eights", "led-cribbage",
    "led-gin-rummy", "led-go-fish", "led-hearts", "led-memory-match",
    "led-poker", "led-solitaire", "led-spades", "led-war",
)

/**
 * Copies a game's Python files out of the app, so that Python can import them
 * as plain files. Returns the folder that holds games/ and stubs/.
 */
fun unpackGame(context: Context, folder: String): File {
    val version = context.packageManager.getPackageInfo(context.packageName, 0).lastUpdateTime
    val root = File(context.noBackupFilesDir, "python-$version")
    context.noBackupFilesDir.listFiles()
        ?.filter { it.name.startsWith("python-") && it != root }
        ?.forEach { it.deleteRecursively() }
    val games = if (folder == "led-card-table") AT_THE_TABLE + folder else listOf(folder)
    for (part in listOf("stubs") + games.map { "games/$it" }) {
        val done = File(root, "$part.done")
        if (done.exists()) continue
        copyAssets(context, "python/$part", File(root, part))
        done.writeText("")
    }
    return root
}

private fun copyAssets(context: Context, from: String, to: File) {
    val names = context.assets.list(from).orEmpty()
    if (names.isEmpty()) {
        to.parentFile?.mkdirs()
        context.assets.open(from).use { input -> to.outputStream().use(input::copyTo) }
    } else {
        names.forEach { copyAssets(context, "$from/$it", File(to, it)) }
    }
}
