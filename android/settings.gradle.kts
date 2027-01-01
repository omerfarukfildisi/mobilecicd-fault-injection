pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        if (System.getenv("FI_PRIVATE_DEP") == "1") {
            // Private artifact registry (GitHub Packages).
            maven {
                url = uri("https://maven.pkg.github.com/omerfarukfildisi/fi-private-maven")
                val user = System.getenv("FI_MAVEN_USER")
                val token = System.getenv("FI_MAVEN_TOKEN")
                if (user != null && token != null) {
                    credentials {
                        username = user
                        password = token
                    }
                }
            }
        }
    }
}

rootProject.name = "FIApp"
include(":app")
