import SwiftUI
import UIKit

/// Kind of feedback a drafted email is about.
nonisolated enum FeedbackKind {
    case bugReport
    case featureRequest

    var label: String {
        switch self {
        case .bugReport: return String(localized: "bug report")
        case .featureRequest: return String(localized: "feature request")
        }
    }
}

/// Builds the feedback email draft. The draft carries only the subject and the device
/// summary; feed addresses, article content and the library are never added.
nonisolated enum Feedback {
    /// Address that receives bug reports and feature requests.
    static let address = "feedback@plaintxtoffice.com"
    /// Web form for bug reports and feature requests, for people without an email app.
    static let webFormURL = URL(string: "https://plaintxtoffice.com/feedback/")!
    /// The hint shown on the screen, in the owner's wording.
    static let hint = "For a bug, please include what you did and what happened."

    /// Three lines: app version and build, system name and version, then device model.
    static func deviceSummary(
        appName: String,
        version: String,
        build: String,
        systemName: String,
        systemVersion: String,
        model: String
    ) -> String {
        "\(appName) \(version) (\(build))\n\(systemName) \(systemVersion)\n\(model)"
    }

    /// Draft body: blank lines for the user's message, ending with the device summary.
    static func emailBody(deviceSummary: String) -> String {
        "\n\n" + deviceSummary
    }

    static func subject(for kind: FeedbackKind) -> String {
        "PlainRSS \(kind.label) (iOS)"
    }

    /// A `mailto:` address that opens a draft to `address` in the user's email app.
    static func emailURL(kind: FeedbackKind, deviceSummary: String) -> URL? {
        var components = URLComponents()
        components.scheme = "mailto"
        components.path = address
        components.queryItems = [
            URLQueryItem(name: "subject", value: subject(for: kind)),
            URLQueryItem(name: "body", value: emailBody(deviceSummary: deviceSummary)),
        ]
        return components.url
    }

    /// Hardware model identifier, such as `iPhone17,1`. Names the device model, not the device.
    static func modelIdentifier() -> String {
        var system = utsname()
        uname(&system)
        return withUnsafeBytes(of: &system.machine) { bytes in
            String(decoding: bytes.prefix { $0 != 0 }, as: UTF8.self)
        }
    }
}

extension Feedback {
    /// App and device facts that help reproduce a report. Never includes feeds or articles.
    @MainActor static func currentDeviceSummary() -> String {
        let info = Bundle.main.infoDictionary
        return deviceSummary(
            appName: "PlainRSS",
            version: info?["CFBundleShortVersionString"] as? String ?? "",
            build: info?["CFBundleVersion"] as? String ?? "",
            systemName: UIDevice.current.systemName,
            systemVersion: UIDevice.current.systemVersion,
            model: modelIdentifier()
        )
    }
}

/// Lets the user draft a bug report or feature request email, or open the web form.
struct FeedbackView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL
    @State private var errorMessage: String?
    @State private var mailDraft: MailDraft?

    var body: some View {
        NavigationStack {
            List {
                Section {
                    Text("Found a problem or have an idea? The email includes only your app version and build, device model, and iOS version. Your feeds and articles are never included.")
                    Text("Nothing is sent until you send it.")
                    Text(Feedback.hint)
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                        .accessibilityIdentifier("feedbackHint")
                }
                Section {
                    Button("Report a Bug", systemImage: "ladybug") { sendEmail(.bugReport) }
                        .accessibilityIdentifier("feedbackReportBugButton")
                    Button("Request a Feature", systemImage: "lightbulb") { sendEmail(.featureRequest) }
                        .accessibilityIdentifier("feedbackRequestFeatureButton")
                    Button("Use the Web Form", systemImage: "safari") {
                        open(Feedback.webFormURL, failure: "The web form couldn’t be opened. Use Report a Bug or Request a Feature to write an email instead.")
                    }
                    .accessibilityIdentifier("feedbackWebFormButton")
                } footer: {
                    if let errorMessage {
                        Text(errorMessage)
                            .foregroundStyle(.red)
                            .accessibilityIdentifier("feedbackError")
                    }
                }
            }
            .navigationTitle("Send Feedback")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                        .accessibilityIdentifier("feedbackDone")
                }
            }
            .sheet(item: $mailDraft) { draft in
                MailComposer(draft: draft).ignoresSafeArea()
            }
        }
    }

    private func sendEmail(_ kind: FeedbackKind) {
        let summary = Feedback.currentDeviceSummary()
        if MailComposer.canSendMail {
            mailDraft = MailDraft(
                subject: Feedback.subject(for: kind),
                body: Feedback.emailBody(deviceSummary: summary)
            )
            return
        }
        let failure: LocalizedStringResource = "No email app is set up on this device. Use the Web Form instead."
        guard let url = Feedback.emailURL(kind: kind, deviceSummary: summary) else {
            errorMessage = String(localized: failure)
            return
        }
        open(url, failure: failure)
    }

    private func open(_ url: URL, failure: LocalizedStringResource) {
        openURL(url) { accepted in
            errorMessage = accepted ? nil : String(localized: failure)
        }
    }
}

#Preview {
    FeedbackView()
}
