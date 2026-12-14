import MessageUI
import SwiftUI

/// One feedback email for the system mail sheet: only a subject and the device summary.
struct MailDraft: Identifiable {
    let id = UUID()
    let subject: String
    let body: String
}

/// Shows the system mail sheet with a feedback draft to `Feedback.address`. Nothing is sent
/// unless the user sends it.
struct MailComposer: UIViewControllerRepresentable {
    @Environment(\.dismiss) private var dismiss
    let draft: MailDraft

    /// True when Mail has an account that can send. Otherwise the app falls back to `mailto:`.
    static var canSendMail: Bool { MFMailComposeViewController.canSendMail() }

    func makeCoordinator() -> Coordinator { Coordinator(dismiss: dismiss) }

    func makeUIViewController(context: Context) -> MFMailComposeViewController {
        let composer = MFMailComposeViewController()
        composer.mailComposeDelegate = context.coordinator
        composer.setToRecipients([Feedback.address])
        composer.setSubject(draft.subject)
        composer.setMessageBody(draft.body, isHTML: false)
        return composer
    }

    func updateUIViewController(_ uiViewController: MFMailComposeViewController, context: Context) {}

    final class Coordinator: NSObject, MFMailComposeViewControllerDelegate {
        private let dismiss: DismissAction

        init(dismiss: DismissAction) { self.dismiss = dismiss }

        nonisolated func mailComposeController(
            _ controller: MFMailComposeViewController,
            didFinishWith result: MFMailComposeResult,
            error: Error?
        ) {
            Task { @MainActor in self.dismiss() }
        }
    }
}
