package com.orbitresearch.ledgames

import android.media.AudioDeviceCallback
import android.media.AudioDeviceInfo
import android.media.AudioManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.Process
import android.util.Log
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import com.orbit.olympus_sdk.OlympusActivity
import com.orbit.olympus_sdk.OlympusApplication
import com.orbit.olympus_sdk.input.OlympusKeyEvent
import java.io.File
import kotlin.concurrent.thread

private val PRIVATE_LISTENING = setOf(
    AudioDeviceInfo.TYPE_WIRED_HEADPHONES, AudioDeviceInfo.TYPE_WIRED_HEADSET,
    AudioDeviceInfo.TYPE_BLUETOOTH_A2DP, AudioDeviceInfo.TYPE_USB_HEADSET,
    AudioDeviceInfo.TYPE_USB_DEVICE, 26, // 26 is TYPE_BLE_HEADSET
)

/** What a game may ask for. orbit/runner.py calls these on the game's thread. */
@Suppress("unused")
class Host(private val player: Player, private val audio: AudioManager) {
    fun say(text: String) {
        // To see it: adb shell setprop log.tag.LedGames DEBUG
        if (Log.isLoggable("LedGames", Log.DEBUG)) Log.d("LedGames", text)
        OlympusApplication.instance?.speakTextWithUtteranceId(text, "game")
    }

    fun hush() {
        OlympusApplication.instance?.stopSpeakingAsync()
    }

    /** Can left and right be told apart? The device's own speaker is mono. */
    fun stereo(): Boolean = audio.getDevices(AudioManager.GET_DEVICES_OUTPUTS)
        .any { it.type in PRIVATE_LISTENING }

    fun bank(folder: String) = player.bank(folder)

    fun play(channel: Int, pieces: String, left: Float, right: Float, loops: Int) {
        if (channel == announcer) player.stopAnnouncement()
        player.mixer.play(channel, parsePieces(pieces), left, right, loops)
    }

    fun volume(channel: Int, left: Float, right: Float) = player.mixer.volume(channel, left, right)

    /** The announcement is the only file, and it has a channel of its own. */
    fun playFile(channel: Int, volume: Float) {
        announcer = channel
        player.playAnnouncement(volume)
    }

    fun stop(channel: Int) {
        if (channel == announcer) player.stopAnnouncement()
        player.mixer.stop(channel)
    }

    fun busy(channel: Int): Boolean =
        player.mixer.isPlaying(channel) || channel == announcer && player.isAnnouncing()

    private var announcer = -1
}

/**
 * Runs one game, which has its own menus. This screen has no widgets, so every
 * key comes to onKeyboardEvent, and goes on to the game's own thread.
 */
class GameActivity : OlympusActivity(), Leavable {
    private val main = Handler(Looper.getMainLooper())
    private lateinit var audio: AudioManager
    private lateinit var folder: String

    @Volatile
    private var player: Player? = null

    @Volatile
    private var game: PyObject? = null

    @Volatile
    private var closed = false

    @Volatile
    private var shown = false

    private val devices = object : AudioDeviceCallback() {
        override fun onAudioDevicesAdded(added: Array<out AudioDeviceInfo>) = tell("speakers")
        override fun onAudioDevicesRemoved(removed: Array<out AudioDeviceInfo>) = tell("speakers")
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        folder = requireNotNull(intent.getStringExtra(FOLDER))
        audio = getSystemService(AudioManager::class.java)
        audio.registerAudioDeviceCallback(devices, main)
        thread(name = "game") { runGame() }
    }

    private fun runGame() {
        Process.setThreadPriority(Process.THREAD_PRIORITY_DISPLAY)
        try {
            val app = application as LedGamesApp
            if (!Python.isStarted()) Python.start(AndroidPlatform(app))
            val code = unpackGame(app, folder)
            val made = Player(app, folder)
            val data = File(filesDir, "games").apply { mkdirs() }
            val runner = Python.getInstance().getModule("orbit.runner").callAttr(
                "start", Host(made, audio), folder, code.path, data.path,
                app.openingAnnouncements,
            )
            player = made
            game = runner
            main.post { if (shown) made.start() else tell("pause") }
            if (!closed) runner.callAttr("run")
        } catch (error: Exception) {
            Log.e("LedGames", "$folder stopped", error)
            OlympusApplication.instance?.speakTextWithUtteranceId(
                getString(R.string.failed), "failed",
            )
        }
        game = null
        // A moment later. Otherwise the menu would get the end of the same key
        // press, and close the app.
        main.postDelayed(::finish, 500)
    }

    private fun tell(what: String) {
        game?.callAttr(what)
    }

    override fun onResume() {
        super.onResume()
        shown = true
        player?.start()
        tell("resume")
    }

    override fun onPause() {
        shown = false
        tell("pause")
        player?.stop()
        super.onPause()
    }

    override fun onDestroy() {
        closed = true
        tell("close")
        main.removeCallbacksAndMessages(null)
        audio.unregisterAudioDeviceCallback(devices)
        super.onDestroy()
    }

    /** Space with Z, and Space with dots 1 5: one step back in the game. */
    override fun leave() = tell("leave")

    override fun onKeyboardEvent(olympusKeyEvent: OlympusKeyEvent): Boolean {
        val android = olympusKeyEvent.androidKeyEvent
        if (Log.isLoggable("LedGames", Log.DEBUG)) {
            Log.d(
                "LedGames",
                "key ${olympusKeyEvent.keyCode} action ${olympusKeyEvent.action} android $android",
            )
        }
        game?.callAttr(
            "key", android?.keyCode ?: olympusKeyEvent.keyCode, olympusKeyEvent.action,
            android?.isShiftPressed == true, android?.isCtrlPressed == true,
        )
        return true
    }

    companion object {
        const val FOLDER = "folder"
    }
}
