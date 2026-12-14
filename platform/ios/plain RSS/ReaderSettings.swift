import SwiftUI
import SwiftData

nonisolated enum ArticleOrder: String, CaseIterable {
    case newest = "Newest first", oldest = "Oldest first", title = "Title", unread = "Unread first"
}
nonisolated enum FeedOrder: String, CaseIterable {
    case title = "Title", unread = "Unread count", updated = "Recently refreshed"
}
nonisolated enum DateDisplay: String, CaseIterable {
    case automatic = "Relative, then date", relative = "Relative", date = "Date", dateTime = "Date and time"

    func text(_ date: Date?, now: Date = Date(), locale: Locale = .current, timeZone: TimeZone = .current) -> String {
        guard let date else { return "Date unavailable" }
        let age = now.timeIntervalSince(date)
        if self == .relative || (self == .automatic && age >= 0 && age < 604800) {
            if age >= 0 && age < 60 { return "Just now" }
            let formatter = RelativeDateTimeFormatter()
            formatter.locale = locale
            formatter.unitsStyle = .abbreviated
            return formatter.localizedString(for: date, relativeTo: now)
        }
        let formatter = DateFormatter()
        formatter.locale = locale; formatter.timeZone = timeZone
        formatter.dateStyle = .medium
        formatter.timeStyle = self == .dateTime ? .short : .none
        return formatter.string(from: date)
    }
}

/// The app's version as shown in Settings, such as "1.1.1 (5)".
nonisolated enum AppVersion {
    static func text(version: String?, build: String?) -> String {
        guard let version, !version.isEmpty else { return "Unknown" }
        guard let build, !build.isEmpty else { return version }
        return "\(version) (\(build))"
    }

    static var current: String {
        let info = Bundle.main.infoDictionary
        return text(version: info?["CFBundleShortVersionString"] as? String, build: info?["CFBundleVersion"] as? String)
    }
}

/// Pages on plaintxtoffice.com and GitHub that the About screen and Settings open.
nonisolated enum AppLinks {
    /// The app's page on plaintxtoffice.com.
    static let website = URL(string: "https://plaintxtoffice.com/apps/plain-rss/")!
    /// The app's own privacy policy, which replaces the privacy text the app used to carry.
    static let privacy = URL(string: "https://plaintxtoffice.com/apps/plain-rss/privacy/")!
    /// The app's own Terms of Service.
    static let terms = URL(string: "https://plaintxtoffice.com/apps/plain-rss/terms/")!
    /// The user manual on GitHub.
    static let userManual = URL(string: "https://github.com/PlainTxtOffice/plain-rss/blob/main/docs/USER_MANUAL.md")!
}

/// The Appearance setting: follow the device, or always light or always dark.
nonisolated enum AppearanceChoice: String, CaseIterable, Identifiable {
    case system, light, dark

    /// The `UserDefaults` key the setting is saved under.
    static let storageKey = "appearance"

    var id: String { rawValue }

    var label: String {
        switch self {
        case .system: return String(localized: "System")
        case .light: return String(localized: "Light")
        case .dark: return String(localized: "Dark")
        }
    }

    /// The scheme for `.preferredColorScheme(_:)`; `nil` follows the device.
    var colorScheme: ColorScheme? {
        switch self {
        case .system: return nil
        case .light: return .light
        case .dark: return .dark
        }
    }

    /// Reads a saved value; anything unknown or missing means System.
    init(stored: String?) {
        self = stored.flatMap(AppearanceChoice.init(rawValue:)) ?? .system
    }

    /// The choice saved in `defaults`, or System when none is saved.
    static func saved(in defaults: UserDefaults) -> AppearanceChoice {
        AppearanceChoice(stored: defaults.string(forKey: storageKey))
    }

    /// Saves this choice where `@AppStorage(AppearanceChoice.storageKey)` reads it.
    func save(to defaults: UserDefaults) {
        defaults.set(rawValue, forKey: Self.storageKey)
    }
}

/// Feed responses have validators stored in SwiftData, but no reusable HTTP cache.
nonisolated enum FeedTransport {
    static func configuration() -> URLSessionConfiguration {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.urlCache = nil
        configuration.httpCookieStorage = nil
        configuration.urlCredentialStorage = nil
        configuration.httpShouldSetCookies = false
        configuration.requestCachePolicy = .reloadIgnoringLocalCacheData
        // A server that keeps trickling data cannot hold a refresh open for long.
        configuration.timeoutIntervalForResource = 90
        return configuration
    }
}

/// The folders whose feeds are hidden in the feed list, kept as one string so it fits a preference.
struct CollapsedFolders: Equatable {
    /// The key for the group of feeds in no folder. Folder IDs are UUIDs, so it cannot match one.
    nonisolated static let unfiled = "unfiled"
    /// The keys for the built-in Podcasts and YouTube groups.
    nonisolated static let podcasts = "podcasts"
    nonisolated static let youTube = "youtube"
    private(set) var ids: Set<String>

    init(stored: String) {
        ids = Set(stored.split(separator: "\n", omittingEmptySubsequences: true).map(String.init))
    }

    /// Sorted, so the same set always stores the same text.
    var stored: String { ids.sorted().joined(separator: "\n") }

    func contains(_ id: String) -> Bool { ids.contains(id) }

    mutating func toggle(_ id: String) {
        if ids.contains(id) { ids.remove(id) } else { ids.insert(id) }
    }

    mutating func expand(_ id: String) { ids.remove(id) }
}

enum ReaderLibrary {
    static func articles(_ articles: [Article], order: ArticleOrder = .newest) -> [Article] {
        articles.sorted { lhs, rhs in
            switch order {
            case .title:
                let comparison = lhs.title.localizedStandardCompare(rhs.title)
                if comparison != .orderedSame { return comparison == .orderedAscending }
            case .unread:
                if lhs.isRead != rhs.isRead { return !lhs.isRead }
            default: break
            }
            // Missing publication dates always follow dated articles, in either direction.
            if lhs.publishedAt != rhs.publishedAt {
                guard let left = lhs.publishedAt else { return false }
                guard let right = rhs.publishedAt else { return true }
                return order == .oldest ? left < right : left > right
            }
            // Undated articles rank by when the app first saw them, so a new one is never the first to be trimmed.
            if lhs.publishedAt == nil, lhs.fetchedAt != rhs.fetchedAt {
                return order == .oldest ? lhs.fetchedAt < rhs.fetchedAt : lhs.fetchedAt > rhs.fetchedAt
            }
            let left = (lhs.feed?.url ?? "") + "\u{0}" + lhs.guid
            let right = (rhs.feed?.url ?? "") + "\u{0}" + rhs.guid
            if left != right { return left < right }
            if lhs.fetchedAt != rhs.fetchedAt { return lhs.fetchedAt > rhs.fetchedAt }
            return String(describing: lhs.persistentModelID) < String(describing: rhs.persistentModelID)
        }
    }
    static func feeds(_ feeds: [Feed], order: FeedOrder, unreadCount: (Feed) -> Int = { $0.unreadCount }) -> [Feed] {
        let counts = order == .unread ? Dictionary(feeds.map { ($0.persistentModelID, unreadCount($0)) }, uniquingKeysWith: { first, _ in first }) : [:]
        return feeds.sorted { lhs, rhs in
            if order == .unread, let left = counts[lhs.persistentModelID], let right = counts[rhs.persistentModelID], left != right { return left > right }
            if order == .updated, lhs.lastFetchedAt != rhs.lastFetchedAt {
                return (lhs.lastFetchedAt ?? .distantPast) > (rhs.lastFetchedAt ?? .distantPast)
            }
            let comparison = lhs.title.localizedStandardCompare(rhs.title)
            return comparison == .orderedSame ? lhs.url < rhs.url : comparison == .orderedAscending
        }
    }
    static func excess(in feed: Feed, limit: Int) -> [Article] {
        Array(articles(feed.articles.filter { !$0.isStarred }).dropFirst(max(1, limit)))
    }
    static func trim(_ feed: Feed, limit: Int, context: ModelContext) {
        for article in excess(in: feed, limit: limit) { context.delete(article) }
    }
    static func remove(_ folder: FeedFolder, feeds: [Feed], context: ModelContext) {
        for feed in feeds where feed.folderID == folder.id { feed.folderID = nil }
        context.delete(folder)
    }
    static func folderName(_ input: String, excluding id: String? = nil, folders: [FeedFolder]) -> String? {
        let name = input.trimmingCharacters(in: .whitespacesAndNewlines)
        func matches(_ other: String) -> Bool { other.caseInsensitiveCompare(name) == .orderedSame }
        // An existing folder may already carry a built-in group's name; saving it unchanged is allowed.
        let keepsOwnName = folders.contains { $0.id == id && matches($0.name) }
        guard !name.isEmpty, name.count <= 80,
              keepsOwnName || !FeedSections.reservedNames.contains(where: matches),
              !folders.contains(where: { $0.id != id && $0.name.caseInsensitiveCompare(name) == .orderedSame }) else { return nil }
        return name
    }
}

struct ReaderSettingsView: View {
    @Environment(\.modelContext) private var context
    @Environment(\.dismiss) private var dismiss
    @Query private var feeds: [Feed]
    @AppStorage("articleRetention") private var retention = 200
    @AppStorage("articleOrder") private var articleOrder = ArticleOrder.newest.rawValue
    @AppStorage("feedOrder") private var feedOrder = FeedOrder.title.rawValue
    @AppStorage("dateDisplay") private var dateDisplay = DateDisplay.automatic.rawValue
    @AppStorage("refreshOnOpen") private var refreshOnOpen = true
    @AppStorage("quietFeedDays") private var quietFeedDays = QuietFeedWarning.defaultDays
    @AppStorage("showEmptyFolders") private var showEmptyFolders = true
    @AppStorage(AppearanceChoice.storageKey) private var appearance = AppearanceChoice.system.rawValue
    @State private var confirmRetention = false
    @State private var showingFeedback = false
    @State private var error: String?
    var body: some View {
        NavigationStack {
            Form {
                Section("Appearance") {
                    Picker("Appearance", selection: $appearance) {
                        ForEach(AppearanceChoice.allCases) { Text($0.label).tag($0.rawValue) }
                    }
                    .pickerStyle(.segmented)
                    .labelsHidden()
                    .accessibilityIdentifier("appearancePicker")
                }
                Section {
                    Picker("Articles per feed", selection: $retention) {
                        ForEach([50, 100, 200, 500, 1000], id: \.self) { Text("\($0)").tag($0) }
                    }
                    Button("Apply limit to existing articles…", role: .destructive) { confirmRetention = true }
                        .disabled(feeds.isEmpty)
                } header: { Text("Stored articles") } footer: {
                    Text("Each feed keeps its newest \(retention) articles, plus every starred one.")
                }
                Section {
                    Toggle("Refresh when app opens", isOn: $refreshOnOpen)
                    Picker("Warn about quiet feeds", selection: $quietFeedDays) {
                        ForEach(QuietFeedWarning.allCases, id: \.rawValue) { Text($0.label).tag($0.rawValue) }
                    }
                } header: { Text("Refreshing") } footer: {
                    Text("Checks your feeds when you open the app, at most every 15 minutes. A feed with no new articles for the time you choose shows a warning in the feed list.")
                }
                Section {
                    Toggle("Show empty folders", isOn: $showEmptyFolders)
                        .accessibilityIdentifier("showEmptyFoldersToggle")
                } header: { Text("Feed list") } footer: {
                    Text("Lists Unfiled, Podcasts, YouTube and your own folders even when they hold no feeds.")
                }
                Section("Display") {
                    Picker("Article sorting", selection: $articleOrder) {
                        ForEach(ArticleOrder.allCases, id: \.rawValue) { Text($0.rawValue).tag($0.rawValue) }
                    }
                    Picker("Feed sorting", selection: $feedOrder) {
                        ForEach(FeedOrder.allCases, id: \.rawValue) { Text($0.rawValue).tag($0.rawValue) }
                    }
                    Picker("Article dates", selection: $dateDisplay) {
                        ForEach(DateDisplay.allCases, id: \.rawValue) { Text($0.rawValue).tag($0.rawValue) }
                    }
                }
                Section {
                    Link("How PlainRSS handles your data", destination: AppLinks.privacy)
                } header: { Text("Storage") } footer: {
                    Text("Your feeds and articles stay on this device and can be read offline. Images are never saved.")
                }
                Section {
                    Button("Send Feedback", systemImage: "envelope") { showingFeedback = true }
                        .accessibilityIdentifier("settingsSendFeedbackRow")
                    NavigationLink {
                        AboutView()
                    } label: {
                        Label("About", systemImage: "info.circle")
                    }
                    .accessibilityIdentifier("settingsAboutRow")
                }
            }
            .navigationTitle("Settings")
            .sheet(isPresented: $showingFeedback) { FeedbackView() }
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
            .confirmationDialog("Apply the \(retention)-article limit to every feed?", isPresented: $confirmRetention, titleVisibility: .visible) {
                Button("Delete excess unstarred articles", role: .destructive) {
                    do {
                        for feed in feeds { feed.retentionEnabled = true; ReaderLibrary.trim(feed, limit: retention, context: context) }
                        try context.save()
                    } catch { context.rollback(); self.error = error.localizedDescription }
                }
            } message: {
                Text("Keeps the newest articles and every starred one. This can’t be undone, and the feed may no longer offer the older articles.")
            }
            .alert("Couldn’t save", isPresented: Binding(get: { error != nil }, set: { if !$0 { error = nil } })) {
                Button("OK") { error = nil }
            } message: { Text(error ?? "") }
        }
    }
}

struct FolderManagerView: View {
    @Environment(\.modelContext) private var context
    @Environment(\.dismiss) private var dismiss
    @Query(sort: \FeedFolder.name) private var folders: [FeedFolder]
    @Query private var feeds: [Feed]
    @State private var name = ""
    @State private var editing: FeedFolder?
    @State private var error: String?
    var body: some View {
        NavigationStack {
            Form {
                Section(editing == nil ? "New folder" : "Rename folder") {
                    TextField("Folder name", text: $name)
                    Button(editing == nil ? "Create folder" : "Save name") { save() }
                    if editing != nil { Button("Cancel rename") { editing = nil; name = "" } }
                    if let error { Text(error).foregroundStyle(.red) }
                }
                Section {
                    ForEach(folders) { folder in
                        HStack {
                            Text(folder.name)
                            Spacer()
                            Button("Rename") { editing = folder; name = folder.name }
                            Button("Remove", role: .destructive) {
                                ReaderLibrary.remove(folder, feeds: feeds, context: context)
                                if editing?.id == folder.id { editing = nil; name = "" }
                                persist()
                            }
                        }.buttonStyle(.borderless)
                    }
                } header: { Text("Folders") } footer: {
                    Text("Removing a folder moves its feeds to Unfiled, Podcasts or YouTube. To move a feed, touch and hold it in the feed list.")
                }
            }
            .navigationTitle("Folders")
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
        }
    }
    private func save() {
        guard let valid = ReaderLibrary.folderName(name, excluding: editing?.id, folders: folders) else {
            error = "Use a unique name of 1–80 characters, other than Unfiled, Podcasts or YouTube."; return
        }
        if let editing { editing.name = valid } else { context.insert(FeedFolder(name: valid)) }
        if persist() { editing = nil; name = ""; error = nil }
    }
    @discardableResult private func persist() -> Bool {
        do { try context.save(); return true }
        catch { context.rollback(); self.error = error.localizedDescription; return false }
    }
}

// Merge before retention so repeated refreshes cannot duplicate GUIDs.
enum FeedArticleMerger {
    static func merge(_ parsed: [ParsedArticle], into feed: Feed, sourceURL: URL, context: ModelContext) {
        let existing = Dictionary(feed.articles.map { ($0.guid, $0) }, uniquingKeysWith: { first, _ in first })
        var seen = Set(existing.keys)
        // Feeds list newest first. A new article is stamped just older than the article listed before it, so one
        // at the top counts as newest, and one that retention trimmed and the feed still lists does not return
        // ahead of the articles that were kept.
        let now = Date()
        var previousFetchedAt: Date?
        for item in parsed {
            let guid = item.guid ?? item.link ?? "\(sourceURL.absoluteString)-\(item.title)-\(item.publishedAt?.timeIntervalSince1970 ?? 0)"
            if let article = existing[guid] {
                previousFetchedAt = article.fetchedAt
                // Publishers correct posts after the fact; keep the stored copy current.
                if article.title != item.title { article.title = item.title }
                if article.summary != item.summary { article.summary = item.summary }
                if let html = item.contentHTML, article.contentHTML != html { article.contentHTML = html }
                if let link = item.link, article.link != link { article.link = link }
            }
            guard seen.insert(guid).inserted else { continue }
            let article = Article(guid: guid, title: item.title, link: item.link, summary: item.summary,
                                  contentHTML: item.contentHTML, publishedAt: item.publishedAt)
            article.fetchedAt = previousFetchedAt.map { $0.addingTimeInterval(-0.001) } ?? now
            previousFetchedAt = article.fetchedAt
            article.feed = feed
            context.insert(article)
        }
    }
}
