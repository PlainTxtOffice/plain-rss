import SwiftUI

/// The About screen, opened by the last row in Settings: the app icon, its name and version,
/// links to the app's pages, and Send Feedback.
struct AboutView: View {
    @State private var showingFeedback = false

    var body: some View {
        List {
            Section {
                VStack(spacing: 8) {
                    Image("AboutIcon")
                        .resizable()
                        .scaledToFit()
                        .frame(width: 96, height: 96)
                        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
                        .accessibilityHidden(true)
                    Text(verbatim: "PlainRSS")
                        .font(.title2.bold())
                    Text("Version \(AppVersion.current)")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                        .accessibilityIdentifier("aboutVersion")
                }
                .frame(maxWidth: .infinity)
                .padding(.vertical, 8)
                .accessibilityElement(children: .combine)
            }
            .listRowBackground(Color.clear)

            Section {
                Link(destination: AppLinks.website) { Label("Website", systemImage: "globe") }
                    .accessibilityIdentifier("aboutWebsiteRow")
                Link(destination: AppLinks.privacy) { Label("Privacy Policy", systemImage: "hand.raised") }
                    .accessibilityIdentifier("aboutPrivacyRow")
                Link(destination: AppLinks.terms) { Label("Terms of Service", systemImage: "doc.text") }
                    .accessibilityIdentifier("aboutTermsRow")
                Link(destination: AppLinks.userManual) { Label("User Manual", systemImage: "book") }
                    .accessibilityIdentifier("aboutManualRow")
                Button("Send Feedback", systemImage: "envelope") { showingFeedback = true }
                    .accessibilityIdentifier("aboutSendFeedbackRow")
            } footer: {
                Text(verbatim: "© 2026 Plain Text Office LLC")
                    .frame(maxWidth: .infinity)
                    .padding(.top, 12)
            }
        }
        .navigationTitle("About")
        .navigationBarTitleDisplayMode(.inline)
        .sheet(isPresented: $showingFeedback) { FeedbackView() }
    }
}

#Preview {
    NavigationStack { AboutView() }
}
