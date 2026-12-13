import StoreKit
import SwiftUI

/// Tells a TestFlight build from an App Store build. Both are the same Release binary,
/// so the difference is only known at run time.
enum BuildChannel {
    /// Debug-only launch argument that shows the TestFlight controls in previews and UI tests.
    /// It has no effect in a Release build.
    static let testFlightArgument = "-showTestFlightFeedback"

    /// True when testers installed this build through TestFlight. False on the App Store,
    /// and whenever the App Store cannot say which one it is.
    static func isTestFlight() async -> Bool {
        #if DEBUG
        return showsTestFlightControls(arguments: ProcessInfo.processInfo.arguments)
        #else
        // TestFlight builds are signed by the App Store's sandbox environment and App
        // Store builds by production. Only the environment is read, so an unverified
        // result is good enough.
        guard let result = try? await AppTransaction.shared else { return false }
        return result.unsafePayloadValue.environment == .sandbox
        #endif
    }

    /// Whether a Debug build's launch arguments ask for the TestFlight controls.
    static func showsTestFlightControls(arguments: [String]) -> Bool {
        arguments.contains(testFlightArgument)
    }
}

extension View {
    /// Adds a Send Feedback button to the top of the screen in TestFlight builds, so testers
    /// can report from where they are. App Store builds keep Send Feedback in the More menu only.
    ///
    /// Pass `isEnabled: false` on a screen that shares the display with another one that
    /// already has the button, such as the list columns of the iPad split view.
    func testFlightFeedbackButton(isEnabled: Bool = true) -> some View {
        modifier(TestFlightFeedbackButton(isEnabled: isEnabled))
    }
}

private struct TestFlightFeedbackButton: ViewModifier {
    let isEnabled: Bool

    @State private var isTestFlight = false
    @State private var showFeedback = false

    func body(content: Content) -> some View {
        content
            .toolbar {
                if isTestFlight && isEnabled {
                    ToolbarItem(placement: .topBarLeading) {
                        Button("Send Feedback", systemImage: "envelope") { showFeedback = true }
                            .accessibilityIdentifier("testFlightFeedbackButton")
                    }
                }
            }
            .sheet(isPresented: $showFeedback) { FeedbackView() }
            .task { isTestFlight = await BuildChannel.isTestFlight() }
    }
}
