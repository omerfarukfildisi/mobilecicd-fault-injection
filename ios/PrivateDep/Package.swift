// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "PrivateDep",
    platforms: [.iOS(.v16), .macOS(.v13)],
    dependencies: [
        // Private SDK hosted on an access-controlled remote.
        .package(url: "https://github.com/omerfarukfildisi/fi-private-sdk.git", from: "1.0.0")
    ],
    targets: [
        .target(name: "PrivateDep", dependencies: [.product(name: "FIPrivateSDK", package: "fi-private-sdk")])
    ]
)
