plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

val olympusAar = rootProject.file(
    "${providers.gradleProperty("olympusSdkDir").get()}/libs/olympus-sdk-0.1.0.aar",
)
require(olympusAar.exists()) {
    "Olympus SDK not found at $olympusAar. Set olympusSdkDir in gradle.properties."
}

android {
    namespace = "com.orbitresearch.ledgames"
    compileSdk {
        version = release(37)
    }

    defaultConfig {
        // Not com.orbitresearch: the device sends keys only to apps whose ID
        // starts with "com.orbit." and the dot counts.
        applicationId = "com.orbit.ledgames"
        minSdk = 24
        targetSdk = 36
        versionCode = 6
        versionName = "1.3.1"
        ndk {
            // The Orbit Speak, and the emulator.
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }

    buildTypes {
        debug {
            // A separate app, so debug and release can both be installed.
            applicationIdSuffix = ".debug"
        }
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro",
            )
            // Signed with this PC's debug key, which is enough for sideloading.
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

chaquopy {
    defaultConfig {
        // The same version is needed on this PC. See the README.
        version = "3.14"
    }
}

dependencies {
    implementation(files(olympusAar))
    // A bare AAR does not name what it needs. These come from the SDK's pom.
    implementation("androidx.appcompat:appcompat:1.8.0")
    implementation("androidx.core:core:1.19.1")
    implementation("androidx.lifecycle:lifecycle-viewmodel:2.11.0")
    runtimeOnly("org.jetbrains.kotlin:kotlin-parcelize-runtime:2.4.21")
    testImplementation("junit:junit:4.13.2")
}
