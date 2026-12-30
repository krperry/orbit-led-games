package com.orbitresearch.ledgames

const val SAMPLE_RATE = 48000
private const val MONO = 1
private const val STEREO_AS_MONO = 3

/** Part of the samples. The length counts samples, not frames. */
class Piece(val start: Int, length: Int, val kind: Int) {
    val frames = if (kind == MONO) length else length / 2
}

/** Reads "start:length:kind,start:length:kind". */
fun parsePieces(text: String): List<Piece> = text.split(',').map { part ->
    val (start, length, kind) = part.split(':').map(String::toInt)
    Piece(start, length, kind)
}

/**
 * Mixes the sounds of a game, one on each channel. A new sound on a channel
 * takes the place of the old one. Changes are spread over one block of a few
 * thousandths of a second, so nothing clicks.
 *
 * The game's thread starts sounds, and the audio thread calls [mix]. A sound
 * goes on with the samples it began with when they are changed.
 */
class Mixer(@Volatile var samples: ShortArray) {
    private class Voice(
        val samples: ShortArray,
        val pieces: List<Piece>, var loops: Int, var left: Float, var right: Float,
    ) {
        var piece = 0
        var frame = 0
        var nowLeft = left
        var nowRight = right
        var over = pieces.sumOf { it.frames } == 0
    }

    private val voices = HashMap<Int, Voice>()
    private val fading = ArrayList<Voice>()

    /** loops is how many more times to play, or -1 to go on until stopped. */
    @Synchronized
    fun play(channel: Int, pieces: List<Piece>, left: Float, right: Float, loops: Int) {
        stop(channel)
        voices[channel] = Voice(samples, pieces, loops, left, right)
    }

    @Synchronized
    fun volume(channel: Int, left: Float, right: Float) {
        voices[channel]?.let { it.left = left; it.right = right }
    }

    @Synchronized
    fun stop(channel: Int) {
        val voice = voices.remove(channel) ?: return
        voice.left = 0f
        voice.right = 0f
        fading += voice
    }

    @Synchronized
    fun isPlaying(channel: Int): Boolean = channel in voices

    /** Adds the next frames of every sound to out: left, right, left... */
    @Synchronized
    fun mix(out: FloatArray) {
        out.fill(0f)
        fading.forEach { add(it, out) }
        fading.clear()
        voices.values.forEach { add(it, out) }
        voices.values.removeAll { it.over }
    }

    private fun add(voice: Voice, out: FloatArray) {
        val frames = out.size / 2
        val stepLeft = (voice.left - voice.nowLeft) / frames
        val stepRight = (voice.right - voice.nowRight) / frames
        val samples = voice.samples
        for (i in 0 until frames) {
            if (voice.over) break
            voice.nowLeft += stepLeft
            voice.nowRight += stepRight
            val piece = voice.pieces[voice.piece]
            val at = piece.start + if (piece.kind == MONO) voice.frame else voice.frame * 2
            val first = samples[at] / 32768f
            val second = if (piece.kind == MONO) first else samples[at + 1] / 32768f
            if (piece.kind == STEREO_AS_MONO) {
                val both = (first + second) / 2
                out[2 * i] += both * voice.nowLeft
                out[2 * i + 1] += both * voice.nowRight
            } else {
                out[2 * i] += first * voice.nowLeft
                out[2 * i + 1] += second * voice.nowRight
            }
            next(voice)
        }
        voice.nowLeft = voice.left
        voice.nowRight = voice.right
    }

    private fun next(voice: Voice) {
        voice.frame++
        while (!voice.over && voice.frame >= voice.pieces[voice.piece].frames) {
            voice.frame = 0
            if (++voice.piece < voice.pieces.size) continue
            voice.piece = 0
            if (voice.loops == 0) voice.over = true else if (voice.loops > 0) voice.loops--
        }
    }
}
