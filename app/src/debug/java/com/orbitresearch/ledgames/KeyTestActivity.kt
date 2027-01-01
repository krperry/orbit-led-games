package com.orbitresearch.ledgames

import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.util.Log
import com.orbit.olympus_sdk.OlympusActivity
import com.orbit.olympus_sdk.OlympusApplication
import com.orbit.olympus_sdk.input.OlympusKeyEvent

private const val TAG = "KeyTest"
private const val PAIR = 0 // stands for any code of two keys
private const val QUIET = 900L // milliseconds without a key before the next step
private const val HOLDING = 6_000L // the same while a key is down
private const val PATIENCE = 20_000L // then the key counts as not received

/**
 * Asks for the keys of the Speak one at a time, and says what arrived.
 *
 *     adb shell am start -n com.orbit.ledgames.debug/com.orbitresearch.ledgames.KeyTestActivity
 *     adb logcat -s KeyTest
 */
class KeyTestActivity : OlympusActivity(), Leavable {
    private class Step(val ask: String, vararg val codes: Int)

    private val names = mapOf(
        3007 to "dot 7", 3008 to "dot 8", 3009 to "Space", 3010 to "F1", 3011 to "F2",
        3012 to "F3", 3013 to "F4", 3014 to "Left Arrow", 3015 to "Right Arrow",
        3016 to "Up Arrow", 3017 to "Down Arrow", 3018 to "Select",
    ) + (1..6).associate { 3000 + it to "dot $it" }

    // A key that is held with another one tells its own code first, and then
    // one code of 3200 or more for both. So these wait for any such code.
    private fun both(first: Int, second: Int) =
        Step("Hold ${names[first]}, and press ${names[second]}.", first, PAIR)

    // Not Left Arrow with Select: that is the Speak's own key for Home.
    private val steps = listOf(
        Step("Press F1, the far left key of the bottom row.", 3010),
        Step("Press F2, the next one to the right, just before dot 7.", 3011),
    ) + listOf(3002, 3005, 3018).map { both(3017, it) } + both(3016, 3018) +
        listOf(3001, 3003, 3004, 3006, 3008, 3009).map { both(3015, it) } + both(3018, 3002)

    private val main = Handler(Looper.getMainLooper())
    private val got = linkedSetOf<Int>()
    private val down = mutableSetOf<Int>() // only Select and the arrows tell when
    private val failed = mutableListOf<String>()
    private var at = -1
    private var tries = 0
    private val judge = Runnable { judge() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Log.i(TAG, "start, ${steps.size} steps")
        main.postDelayed({ next("Short key test. Wait for each question.") }, 1000)
    }

    /** Home, or another app: it must not go on talking in the background. */
    override fun onPause() {
        super.onPause()
        finish()
    }

    override fun onDestroy() {
        main.removeCallbacksAndMessages(null)
        super.onDestroy()
    }

    override fun leave() = finish()

    private fun say(text: String) {
        Log.i(TAG, "say: $text")
        OlympusApplication.instance?.speakTextWithUtteranceId(text, "keytest")
    }

    private fun next(before: String) {
        got.clear()
        at++
        if (at < steps.size) {
            say("$before ${steps[at].ask}")
            if (at > 0) main.postDelayed(judge, PATIENCE) // the first one waits for you
        } else {
            val result = if (failed.isEmpty()) "All ${steps.size} worked."
            else "${steps.size - failed.size} of ${steps.size} worked. Not these: " +
                failed.joinToString(" ")
            say("$before The test is over. $result Space with Z closes it.")
        }
    }

    private fun judge() {
        val step = steps[at]
        val good = step.codes.all { if (it == PAIR) got.any { c -> c >= 3200 } else it in got }
        val heard = got.joinToString(" and ") { names[it] ?: "two keys" }
        Log.i(TAG, "${if (good) "PASS" else "FAIL"}: ${step.ask} got $got")
        down.clear()
        val answer = if (good) "Yes." else if (got.isEmpty()) "Nothing came." else "I got $heard."
        if (!good && ++tries < 2) {
            got.clear()
            say("$answer Once more. ${step.ask}")
            main.postDelayed(judge, PATIENCE)
            return
        }
        tries = 0
        if (!good) failed += step.ask
        next(answer)
    }

    override fun onKeyboardEvent(olympusKeyEvent: OlympusKeyEvent): Boolean {
        val code = olympusKeyEvent.androidKeyEvent?.keyCode ?: olympusKeyEvent.keyCode
        Log.i(TAG, "key $code action ${olympusKeyEvent.action} step ${at + 1}")
        val late = olympusKeyEvent.action == 1 && down.remove(code) && code !in got
        if (olympusKeyEvent.action == 0 && code < 3200) down += code
        if (at in steps.indices && !late) { // late: let go after its own step
            got += code
            main.removeCallbacks(judge)
            main.postDelayed(judge, if (down.isEmpty()) QUIET else HOLDING)
        }
        return true
    }
}
