package com.orbitresearch.ledgames

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.media.MediaPlayer
import android.os.Process
import android.util.Log
import kotlin.concurrent.thread

private const val BLOCK = 240 // frames: 5 thousandths of a second

/** Plays a game's sounds, and its opening announcement. */
class Player(private val context: Context, private val first: String) {
    private val firstBank = samplesOf(first)
    val mixer = Mixer(firstBank)

    @Volatile
    private var folder = first
    private var announcement: MediaPlayer? = null

    @Volatile
    private var running = false
    private var audio: Thread? = null

    private fun samplesOf(folder: String) =
        context.assets.open("sounds/$folder.bin").use(::unpackSamples)

    /** Card Table goes to one of its games, or back. Each has its own sounds. */
    fun bank(folder: String) {
        if (folder == this.folder) return
        mixer.samples = if (folder == first) firstBank else samplesOf(folder)
        this.folder = folder
    }

    fun start() {
        if (running) return
        running = true
        audio = thread(name = "game-audio") { run() }
    }

    fun stop() {
        running = false
        audio?.join()
        stopAnnouncement()
    }

    private fun run() {
        Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_AUDIO)
        val format = AudioFormat.Builder()
            .setEncoding(AudioFormat.ENCODING_PCM_FLOAT)
            .setSampleRate(SAMPLE_RATE)
            .setChannelMask(AudioFormat.CHANNEL_OUT_STEREO)
            .build()
        val least = AudioTrack.getMinBufferSize(
            SAMPLE_RATE, AudioFormat.CHANNEL_OUT_STEREO, AudioFormat.ENCODING_PCM_FLOAT,
        )
        @Suppress("DEPRECATION") // its replacement needs Android 8
        val attributes = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_GAME)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .setFlags(AudioAttributes.FLAG_LOW_LATENCY)
            .build()
        val track = AudioTrack.Builder()
            .setAudioAttributes(attributes)
            .setAudioFormat(format)
            .setBufferSizeInBytes(least)
            .build()
        // Start with a short buffer, and make it longer if it runs dry.
        track.setBufferSizeInFrames(BLOCK * 4)
        val block = FloatArray(BLOCK * 2)
        var dry = 0
        track.play()
        while (running) {
            mixer.mix(block)
            for (i in block.indices) block[i] = block[i].coerceIn(-1f, 1f)
            if (track.write(block, 0, block.size, AudioTrack.WRITE_BLOCKING) < 0) break
            if (track.underrunCount > dry) {
                dry = track.underrunCount
                track.setBufferSizeInFrames(track.bufferSizeInFrames + BLOCK)
            }
        }
        if (dry > 0) Log.i("LedGames", "The sound ran dry $dry times")
        track.pause()
        track.flush()
        track.release()
    }

    @Synchronized
    fun playAnnouncement(volume: Float) {
        stopAnnouncement()
        val file = context.assets.openFd("welcome/$folder.ogg")
        announcement = MediaPlayer().apply {
            file.use { setDataSource(it.fileDescriptor, it.startOffset, it.length) }
            setVolume(volume, volume)
            prepare()
            start()
        }
    }

    @Synchronized
    fun stopAnnouncement() {
        announcement?.release()
        announcement = null
    }

    @Synchronized
    fun isAnnouncing(): Boolean = announcement?.isPlaying == true
}
