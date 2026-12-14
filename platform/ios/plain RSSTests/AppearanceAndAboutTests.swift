import Foundation
import SwiftUI
import Testing
@testable import Open_RSS

/// Settings > Appearance, the About screen's links, and the feedback screen's web form.
struct AppearanceAndAboutTests {
    private func freshDefaults() throws -> UserDefaults {
        let name = "AppearanceAndAboutTests.\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: name))
        defaults.removePersistentDomain(forName: name)
        return defaults
    }

    @Test func appearanceDefaultsToSystem() throws {
        let defaults = try freshDefaults()
        #expect(AppearanceChoice.saved(in: defaults) == .system)
        #expect(AppearanceChoice.system.colorScheme == nil)
    }

    @Test(arguments: AppearanceChoice.allCases)
    func appearanceSavesAndReadsBack(choice: AppearanceChoice) throws {
        let defaults = try freshDefaults()
        choice.save(to: defaults)
        #expect(defaults.string(forKey: AppearanceChoice.storageKey) == choice.rawValue)
        #expect(AppearanceChoice.saved(in: defaults) == choice)
    }

    @Test func appearanceOffersSystemLightDarkInOrder() {
        #expect(AppearanceChoice.allCases.map(\.label) == ["System", "Light", "Dark"])
        #expect(AppearanceChoice.light.colorScheme == .light)
        #expect(AppearanceChoice.dark.colorScheme == .dark)
    }

    @Test func unknownStoredAppearanceFallsBackToSystem() {
        #expect(AppearanceChoice(stored: "sepia") == .system)
        #expect(AppearanceChoice(stored: nil) == .system)
    }

    @Test func aboutLinksOpenTheAppsOwnPages() {
        #expect(AppLinks.website.absoluteString == "https://plaintxtoffice.com/apps/plain-rss/")
        #expect(AppLinks.privacy.absoluteString == "https://plaintxtoffice.com/apps/plain-rss/privacy/")
        #expect(AppLinks.terms.absoluteString == "https://plaintxtoffice.com/apps/plain-rss/terms/")
        #expect(AppLinks.userManual.absoluteString == "https://github.com/PlainTxtOffice/plain-rss/blob/main/docs/USER_MANUAL.md")
    }

    @Test func feedbackScreenUsesTheWebFormAndTheOwnersHint() {
        #expect(Feedback.webFormURL.absoluteString == "https://plaintxtoffice.com/feedback/")
        #expect(Feedback.hint == "For a bug, please include what you did and what happened.")
        #expect(Feedback.subject(for: .bugReport) == "PlainRSS bug report (iOS)")
        #expect(Feedback.subject(for: .featureRequest) == "PlainRSS feature request (iOS)")
    }
}
