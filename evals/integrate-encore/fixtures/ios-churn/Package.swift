// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "FitTrack",
    platforms: [.iOS(.v16)],
    products: [
        .library(name: "FitTrack", targets: ["FitTrack"])
    ],
    dependencies: [
        .package(url: "https://github.com/RevenueCat/purchases-ios", from: "4.0.0"),
    ],
    targets: [
        .target(name: "FitTrack", dependencies: [
            .product(name: "RevenueCat", package: "purchases-ios")
        ])
    ]
)
