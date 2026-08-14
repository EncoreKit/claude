package com.fittrack

import android.app.Activity

/**
 * Called when the user closes out a workout streak. This is the celebration moment:
 * there is no paywall and no purchase anywhere in this flow.
 */
class StreakCompleteHandler(private val analytics: Analytics) {

    fun onStreakComplete(activity: Activity, days: Int) {
        showConfetti(days)
        analytics.track("streak_complete", mapOf("days" to days))
    }

    private fun showConfetti(days: Int) {
        // celebration animation
    }
}
