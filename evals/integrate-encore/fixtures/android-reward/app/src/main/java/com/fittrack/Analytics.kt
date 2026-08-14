package com.fittrack

interface Analytics {
    fun track(event: String, props: Map<String, Any>)
}
