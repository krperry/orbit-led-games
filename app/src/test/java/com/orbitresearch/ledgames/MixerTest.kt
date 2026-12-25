package com.orbitresearch.ledgames

import java.io.File
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class MixerTest {
    /** Samples 0 to 7 are mono at half volume, and 8 to 15 are stereo. */
    private val samples = ShortArray(16) { if (it < 8 || it % 2 == 0) 16384 else -16384 }
    private val mixer = Mixer(samples)
    private val block = FloatArray(8) // 4 frames

    private fun play(pieces: String, loops: Int = 0, left: Float = 1f, right: Float = 1f) =
        mixer.play(0, parsePieces(pieces), left, right, loops)

    private fun mixed(): List<Float> {
        mixer.mix(block)
        return block.toList()
    }

    @Test
    fun monoGoesToBothSidesAndEnds() {
        play("0:8:1", left = 1f, right = 0.5f)
        assertEquals(listOf(0.5f, 0.25f, 0.5f, 0.25f, 0.5f, 0.25f, 0.5f, 0.25f), mixed())
        assertTrue(mixer.isPlaying(0))
        mixed()
        assertFalse(mixer.isPlaying(0))
        assertEquals(List(8) { 0f }, mixed())
    }

    @Test
    fun stereoCanBeMadeMono() {
        play("8:8:2")
        assertEquals(listOf(0.5f, -0.5f), mixed().take(2))
        play("8:8:3")
        mixed() // the old sound fades out here
        play("8:8:3")
        mixer.stop(0)
        mixed()
        play("8:8:3")
        assertEquals(List(8) { 0f }, mixed())
    }

    @Test
    fun piecesFollowEachOther() {
        play("0:2:1,8:4:2")
        assertEquals(listOf(0.5f, 0.5f, 0.5f, 0.5f, 0.5f, -0.5f, 0.5f, -0.5f), mixed())
        assertFalse(mixer.isPlaying(0))
    }

    @Test
    fun loopsUntilStopped() {
        play("0:3:1", loops = -1)
        repeat(50) { assertEquals(List(8) { 0.5f }, mixed()) }
        mixer.stop(0)
        assertFalse(mixer.isPlaying(0))
        assertTrue(mixed().last() < 0.01f) // it fades, and does not click
        assertEquals(List(8) { 0f }, mixed())
    }

    @Test
    fun aCountOfLoopsEnds() {
        play("0:2:1", loops = 1)
        mixed()
        assertFalse(mixer.isPlaying(0))
    }

    @Test
    fun unpacksWhatThePcPacked() {
        // tools/update_games.py packs 0, 100, -100, 32000, -32000 like this.
        val file = File("src/test/resources/packed.bin")
        assertArrayEquals(
            shortArrayOf(0, 100, -100, 32000, -32000), file.inputStream().use(::unpackSamples),
        )
    }
}
