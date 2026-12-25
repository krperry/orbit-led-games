package com.orbitresearch.ledgames

import java.io.InputStream
import java.util.zip.InflaterInputStream

/**
 * Reads the samples that tools/update_games.py packed: all the low bytes, then
 * all the high bytes, of the change of the change of each sample.
 */
fun unpackSamples(packed: InputStream): ShortArray {
    val bytes = InflaterInputStream(packed, java.util.zip.Inflater(), 1 shl 16).use { it.readBytes() }
    val count = bytes.size / 2
    val samples = ShortArray(count)
    var change = 0
    var sample = 0
    for (i in 0 until count) {
        change += (bytes[i].toInt() and 0xff) or (bytes[count + i].toInt() shl 8)
        sample += change
        samples[i] = sample.toShort()
    }
    return samples
}
