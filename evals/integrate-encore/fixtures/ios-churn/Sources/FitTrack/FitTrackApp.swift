import SwiftUI

@main
struct FitTrackApp: App {
    var body: some Scene {
        WindowGroup {
            RootView()
        }
    }
}

struct RootView: View {
    @State private var showPaywall = false

    var body: some View {
        VStack {
            Text("FitTrack")
            Button("Go Premium") { showPaywall = true }
        }
        .sheet(isPresented: $showPaywall) {
            PaywallView(isPresented: $showPaywall)
        }
    }
}
