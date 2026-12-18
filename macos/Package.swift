// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "AgastyaApp",
    platforms: [
        .macOS(.v14)
    ],
    products: [
        .executable(name: "AgastyaApp", targets: ["AgastyaApp"])
    ],
    targets: [
        .executableTarget(
            name: "AgastyaApp",
            path: "Sources/AgastyaApp",
            linkerSettings: [
                .linkedFramework("AppKit"),
                .linkedFramework("SwiftUI"),
                .linkedFramework("CoreGraphics"),
                .linkedFramework("ApplicationServices"),
                .linkedFramework("Speech"),
                .linkedFramework("AVFoundation")
            ]
        )
    ]
)
