plugins {
    id("com.android.application")
}

android {
    namespace = "com.example.fi.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.example.fi.app"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
    }

    signingConfigs {
        create("release") {
            val keystore = System.getenv("FI_KEYSTORE")
            if (keystore != null) {
                storeFile = file(keystore)
                storePassword = System.getenv("FI_STORE_PASS")
                keyAlias = System.getenv("FI_KEY_ALIAS")
                keyPassword = System.getenv("FI_KEY_PASS")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    if (System.getenv("FI_PRIVATE_DEP") == "1") {
        implementation("com.example.fi:private-lib:1.0.0")
    }
}
