import SwiftUI
import RevenueCat

struct PaywallView: View {
    @Binding var isPresented: Bool

    var body: some View {
        VStack(spacing: 16) {
            Text("FitTrack Premium")
                .font(.title)
            Text("Unlimited workouts, advanced stats, and no ads.")
            Button("Subscribe") { subscribe() }
            Button("Not now") { dismissPaywall() }
        }
        .padding()
    }

    private func subscribe() {
        // RevenueCat purchase flow lives here in the real app.
    }

    private func dismissPaywall() {
        isPresented = false
    }
}
