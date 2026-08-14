plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.fittrack"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.fittrack"
        minSdk = 26
        targetSdk = 34
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.12.0")
    implementation("com.android.billingclient:billing-ktx:6.1.0")
}
