import SwiftUI
import SwiftData
import UniformTypeIdentifiers

enum FeedFilter: Hashable {
    case all
    case unread
    case starred
    case feed(String)
    case folder(String)
    case unfiled
    case podcasts
    case youTube
}

struct ContentView: View {
    @Environment(\.modelContext) private var modelContext
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass
    @Query(sort: \Feed.title) private var feeds: [Feed]
    @Query(sort: \FeedFolder.name) private var folders: [FeedFolder]
    @Query(filter: #Predicate<Article> { $0.isRead == false }) private var unreadArticles: [Article]
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage("refreshOnOpen") private var refreshOnOpen = true
    @AppStorage("lastAutoRefresh") private var lastAutoRefresh = 0.0
    @AppStorage("articleRetention") private var retention = 200
    @AppStorage("articleOrder") private var articleOrder = ArticleOrder.newest.rawValue
    @AppStorage("feedOrder") private var feedOrder = FeedOrder.title.rawValue
    @AppStorage("collapsedFolders") private var collapsedFolders = ""
    @AppStorage("quietFeedDays") private var quietFeedDays = QuietFeedWarning.defaultDays
    @AppStorage("showEmptyFolders") private var showEmptyFolders = true
    private var collapsed: CollapsedFolders { CollapsedFolders(stored: collapsedFolders) }
    @State private var showingSettings = false
    @State private var showingFolders = false
    @State private var feedToDelete: Feed?
    @State private var feedToRename: Feed?
    @State private var renameText = ""
    @State private var searchText = ""
    @State private var confirmMarkAllRead = false

    private var unreadCounts: [PersistentIdentifier: Int] {
        unreadArticles.reduce(into: [:]) { counts, article in
            if let id = article.feed?.persistentModelID { counts[id, default: 0] += 1 }
        }
    }
    private var sortedFeeds: [Feed] {
        let counts = unreadCounts
        return ReaderLibrary.feeds(feeds, order: FeedOrder(rawValue: feedOrder) ?? .title) { counts[$0.persistentModelID] ?? 0 }
    }
    // Nil on iPhone so launch shows the feed list; a selection would push straight to articles.
    @State private var feedFilter: FeedFilter?
    @State private var selectedArticle: Article?
    @State private var preferredColumn: NavigationSplitViewColumn = .sidebar
    @State private var showingFeedback = false
    @State private var isAddingFeed = false
    @State private var isImportingOPML = false
    @State private var exportDocument: OPMLDocument?
    @State private var importSummary: String?
    @State private var isRefreshing = false
    @State private var errorMessage: String?

    private var visibleArticles: [Article] {
        let articles: [Article]
        switch feedFilter {
        case .all, .none:
            articles = feeds.flatMap(\.articles)
        case .unread:
            articles = unreadArticles
        case .starred:
            articles = feeds.flatMap(\.articles).filter(\.isStarred)
        case .folder, .unfiled, .podcasts, .youTube:
            let group = feedFilter?.section
            articles = feeds.filter { section(of: $0) == group }.flatMap(\.articles)
        case .feed(let url):
            articles = feeds.first { $0.url == url }?.articles ?? []
        }
        let query = searchText.trimmingCharacters(in: .whitespacesAndNewlines)
        let matching = query.isEmpty ? articles : articles.filter {
            $0.title.localizedStandardContains(query) || $0.summary.localizedStandardContains(query)
        }
        return ReaderLibrary.articles(matching, order: ArticleOrder(rawValue: articleOrder) ?? .newest)
    }

    private var navigationTitle: String {
        switch feedFilter {
        case .all, .none: return "All Articles"
        case .unread: return "Unread"
        case .starred: return "Starred"
        case .folder(let id): return folders.first { $0.id == id }?.name ?? "Folder"
        case .unfiled, .podcasts, .youTube: return feedFilter?.section?.builtInName ?? "Folder"
        case .feed(let url): return feeds.first { $0.url == url }?.title ?? "Articles"
        }
    }

    /// On iPhone each screen fills the display, so each one gets the TestFlight feedback button.
    /// The iPad split view always shows the reader column, which carries the only button there.
    private var showsFeedbackOnLists: Bool { horizontalSizeClass == .compact }

    private var showsFeedTitleInRows: Bool {
        if case .feed = feedFilter { return false }
        return true
    }

    var body: some View {
        splitViewWithAlerts
            .sheet(isPresented: $showingSettings, onDismiss: { selectedArticle = nil }) { ReaderSettingsView() }
            .sheet(isPresented: $showingFolders, onDismiss: { feedFilter = horizontalSizeClass == .regular ? .all : nil }) { FolderManagerView() }
            .confirmationDialog("Remove feed and all its articles?", isPresented: Binding(get: { feedToDelete != nil }, set: { if !$0 { feedToDelete = nil } }), titleVisibility: .visible) {
                Button("Remove feed", role: .destructive) {
                    if let feed = feedToDelete {
                        selectedArticle = nil
                        feedFilter = horizontalSizeClass == .regular ? .all : nil
                        modelContext.delete(feed)
                        do { try modelContext.save() } catch { modelContext.rollback(); errorMessage = error.localizedDescription }
                    }
                    feedToDelete = nil
                }
            } message: { Text("This also deletes starred articles in this feed. Removing a folder keeps its feeds and articles.") }
            .sheet(isPresented: $showingFeedback) { FeedbackView() }
            .sheet(isPresented: $isAddingFeed) {
                AddFeedSheet { input in
                    await addFeed(from: input)
                }
            }
            // .data as well: other apps' OPML type identifiers vary, and the parser rejects non-OPML files.
            .fileImporter(isPresented: $isImportingOPML, allowedContentTypes: [.opml, .xml, .data]) { result in
                Task { await importOPML(from: result) }
            }
            .fileExporter(
                isPresented: Binding(
                    get: { exportDocument != nil },
                    set: { if !$0 { exportDocument = nil } }
                ),
                document: exportDocument,
                contentType: .opml,
                defaultFilename: "PlainRSS Subscriptions"
            ) { result in
                if case .failure(let error) = result {
                    errorMessage = error.localizedDescription
                }
            }
    }

    /// The three columns and their alerts. Split from `body` so the compiler checks
    /// the view in parts; GitHub's slower Macs time out on one long expression.
    private var splitViewWithAlerts: some View {
        splitView
            .alert("RSS Error", isPresented: Binding(
                get: { errorMessage != nil },
                set: { if !$0 { errorMessage = nil } }
            )) {
                Button("OK", role: .cancel) { errorMessage = nil }
            } message: {
                Text(errorMessage ?? "Unknown error")
            }
            .onAppear {
                if horizontalSizeClass == .regular, feedFilter == nil {
                    feedFilter = .all
                }
            }
            .task { await refreshIfStale() }
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { Task { await refreshIfStale() } }
            }
            .alert("Rename Feed", isPresented: Binding(get: { feedToRename != nil }, set: { if !$0 { feedToRename = nil } })) {
                TextField("Feed name", text: $renameText)
                Button("Save") { renameFeed() }
                Button("Cancel", role: .cancel) { feedToRename = nil }
            }
            .confirmationDialog("Mark all shown articles as read?", isPresented: $confirmMarkAllRead, titleVisibility: .visible) {
                Button("Mark as Read") { markVisibleAsRead() }
            }
    }

    private var splitView: some View {
        NavigationSplitView(preferredCompactColumn: $preferredColumn) {
            feedList
        } content: {
            articleList
                .testFlightFeedbackButton(isEnabled: showsFeedbackOnLists)
        } detail: {
            detailColumn
        }
    }

    /// The sidebar: the library, the groups and folders, and their toolbar.
    private var feedList: some View {
        List(selection: $feedFilter) {
            Section("Feeds") {
                Label("All Articles", systemImage: "tray.full")
                    .tag(FeedFilter.all)

                HStack {
                    Label("Unread", systemImage: "circle.inset.filled")
                    Spacer()
                    if !unreadArticles.isEmpty {
                        Text("\(unreadArticles.count)").font(.caption).foregroundStyle(.secondary)
                    }
                }
                .tag(FeedFilter.unread)

                Label("Starred", systemImage: "star.fill")
                    .tag(FeedFilter.starred)

                builtInGroup(.unfiled)
                builtInGroup(.podcasts)
                builtInGroup(.youTube)
                ForEach(folders) { folder in userFolder(folder) }

                if feeds.isEmpty {
                    Button {
                        isAddingFeed = true
                    } label: {
                        Label("Add Your First Feed", systemImage: "plus.circle.fill")
                    }

                    Button {
                        isImportingOPML = true
                    } label: {
                        Label("Import from Another App", systemImage: "square.and.arrow.down")
                    }
                }
            }
        }
        .navigationTitle("PlainRSS")
        .testFlightFeedbackButton(isEnabled: showsFeedbackOnLists)
        .alert("Import Complete", isPresented: Binding(
            get: { importSummary != nil },
            set: { if !$0 { importSummary = nil } }
        )) {
            Button("OK", role: .cancel) { importSummary = nil }
        } message: {
            Text(importSummary ?? "")
        }
        .toolbar { feedListToolbar }
    }

    @ToolbarContentBuilder
    private var feedListToolbar: some ToolbarContent {
        ToolbarItem(placement: .topBarLeading) {
            Button("Folders", systemImage: "folder.badge.gearshape") { showingFolders = true }
        }
        ToolbarItemGroup(placement: .topBarTrailing) {
            Button {
                Task { await refreshAllFeeds() }
            } label: {
                if isRefreshing {
                    ProgressView()
                } else {
                    Label("Refresh", systemImage: "arrow.clockwise")
                }
            }
            .disabled(feeds.isEmpty || isRefreshing)

            Button {
                isAddingFeed = true
            } label: {
                Label("Add Feed", systemImage: "plus")
            }

            Menu {
                Button {
                    isImportingOPML = true
                } label: {
                    Label("Import OPML…", systemImage: "square.and.arrow.down")
                }
                .disabled(isRefreshing)

                Button("Settings", systemImage: "gearshape") { showingSettings = true }
                    .accessibilityIdentifier("readerSettingsButton")

                // The full policy lives on plaintxtoffice.com rather than in the app.
                Link(destination: AppLinks.privacy) {
                    Label("Privacy Policy", systemImage: "hand.raised")
                }
                .accessibilityIdentifier("privacyPolicyButton")

                Button("Send Feedback", systemImage: "envelope") { showingFeedback = true }
                    .accessibilityIdentifier("sendFeedbackButton")

                Button(action: exportFeeds) {
                    Label("Export OPML…", systemImage: "square.and.arrow.up")
                }
                .disabled(feeds.isEmpty)
            } label: {
                Label("More", systemImage: "ellipsis")
            }
        }
    }

    private var detailColumn: some View {
        Group {
            if let selectedArticle {
                ArticleDetailView(article: selectedArticle)
            } else {
                ContentUnavailableView(
                    "Select an Article",
                    systemImage: "doc.text.magnifyingglass"
                )
            }
        }
        .testFlightFeedbackButton()
    }

    @ViewBuilder
    private var emptyArticlesView: some View {
        if feeds.isEmpty {
            ContentUnavailableView {
                Label("No Feeds Yet", systemImage: "dot.radiowaves.up.forward")
            } description: {
                Text("Add an RSS or Atom feed to start reading.")
            } actions: {
                Button("Add Feed") {
                    isAddingFeed = true
                }
                .buttonStyle(.borderedProminent)
            }
        } else if !searchText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            ContentUnavailableView.search(text: searchText)
        } else if feedFilter == .unread {
            ContentUnavailableView(
                "All Caught Up",
                systemImage: "checkmark.circle",
                description: Text("You have no unread articles.")
            )
        } else if feedFilter == .starred {
            ContentUnavailableView(
                "No Starred Articles",
                systemImage: "star",
                description: Text("Tap the star on an article to save it here.")
            )
        } else {
            ContentUnavailableView(
                "No Articles",
                systemImage: "newspaper",
                description: Text("Pull down to refresh.")
            )
        }
    }

    @ViewBuilder
    private var articleList: some View {
        let articles = visibleArticles
        List(selection: $selectedArticle) {
            ForEach(articles) { article in
                ArticleRow(article: article, showsFeedTitle: showsFeedTitleInRows)
                    .tag(article)
                    .swipeActions(edge: .leading) {
                        Button {
                            article.isRead.toggle()
                        } label: {
                            Label(article.isRead ? "Unread" : "Read", systemImage: article.isRead ? "envelope.badge" : "envelope.open")
                        }
                        .tint(.blue)
                    }
                    .swipeActions(edge: .trailing) {
                        Button {
                            article.isStarred.toggle()
                        } label: {
                            Label(article.isStarred ? "Unstar" : "Star", systemImage: article.isStarred ? "star.slash" : "star")
                        }
                        .tint(.orange)
                    }
            }
        }
        .navigationTitle(navigationTitle)
        .searchable(text: $searchText, prompt: "Search articles")
        .refreshable {
            await refreshAllFeeds()
        }
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Button("Mark All as Read", systemImage: "checkmark.circle") { confirmMarkAllRead = true }
                    .disabled(!articles.contains { !$0.isRead })
            }
        }
        .overlay {
            if articles.isEmpty {
                emptyArticlesView
            }
        }
    }
}

// MARK: - Feed actions

// In the same file as the view, so these keep access to its private state.
extension ContentView {
    /// Returns an error message to show, or nil on success.
    private func addFeed(from input: String) async -> String? {
        guard let url = FeedAddress.url(from: input) else {
            return "Enter a valid feed URL."
        }

        if feeds.contains(where: { $0.url == url.absoluteString }) {
            return "That feed is already added."
        }

        guard !isRefreshing else {
            return "Wait for the current refresh to finish, then try again."
        }
        isRefreshing = true
        defer { isRefreshing = false }

        do {
            let (resolved, fetched) = try await FeedFetcher.fetchNew(url: url)
            // Cancel in the Add Feed sheet means the feed is not wanted, even if it had already downloaded.
            try Task.checkCancellation()
            if feeds.contains(where: { $0.url == resolved.absoluteString }) {
                return "That feed is already added."
            }
            try apply(fetched, url: resolved, to: nil)
            try modelContext.save()
            return nil
        } catch {
            return friendlyMessage(for: error)
        }
    }

    private func importOPML(from result: Result<URL, Error>) async {
        let fileURL: URL
        switch result {
        case .success(let url):
            fileURL = url
        case .failure(let error):
            errorMessage = error.localizedDescription
            return
        }

        guard !isRefreshing else {
            errorMessage = "Wait for the current refresh to finish, then try again."
            return
        }

        let importedFeeds: [OPMLFeed]
        do {
            importedFeeds = try await Task.detached(priority: .userInitiated) {
                let isAccessing = fileURL.startAccessingSecurityScopedResource()
                defer {
                    if isAccessing { fileURL.stopAccessingSecurityScopedResource() }
                }
                return try OPMLParser.parse(data: Data(contentsOf: fileURL))
            }.value
        } catch {
            errorMessage = error.localizedDescription
            return
        }

        guard !importedFeeds.isEmpty else {
            importSummary = "No feeds were found in that file."
            return
        }
        // An automatic refresh can have started while the file was being read.
        guard !isRefreshing else {
            errorMessage = "Wait for the current refresh to finish, then try again."
            return
        }

        var knownURLs = Set(feeds.map(\.url))
        var createdFolders: [FeedFolder] = []
        var added: [Feed] = []
        var invalidCount = 0

        for imported in importedFeeds {
            // An http:// entry is stored as https://, the only kind the app loads.
            guard imported.url.contains("://"), let url = FeedAddress.url(from: imported.url) else {
                invalidCount += 1
                continue
            }
            guard knownURLs.insert(url.absoluteString).inserted else { continue }

            let feed = Feed(url: url.absoluteString, title: imported.title)
            feed.folderID = folderID(forImported: imported.folder, created: &createdFolders)
            modelContext.insert(feed)
            added.append(feed)
        }
        let duplicateCount = importedFeeds.count - added.count - invalidCount

        do {
            try modelContext.save()
        } catch {
            errorMessage = error.localizedDescription
            return
        }

        var failures: [String] = []
        if !added.isEmpty {
            isRefreshing = true
            failures = await refresh(added).failures
            isRefreshing = false
        }

        importSummary = Self.importSummaryText(
            addedCount: added.count,
            duplicateCount: duplicateCount,
            invalidCount: invalidCount,
            failures: failures
        )
    }

    /// Finds or creates the local folder for an OPML folder name. Names the app can't use import as unfiled.
    private func folderID(forImported name: String?, created: inout [FeedFolder]) -> String? {
        guard let name = name?.trimmingCharacters(in: .whitespacesAndNewlines), !name.isEmpty else { return nil }
        let known = folders + created
        if let match = known.first(where: { $0.name.caseInsensitiveCompare(name) == .orderedSame }) { return match.id }
        guard let valid = ReaderLibrary.folderName(name, folders: known) else { return nil }
        let folder = FeedFolder(name: valid)
        modelContext.insert(folder)
        created.append(folder)
        return folder.id
    }

    static func importSummaryText(
        addedCount: Int,
        duplicateCount: Int,
        invalidCount: Int,
        failures: [String]
    ) -> String {
        var lines = [addedCount == 1 ? "Added 1 feed." : "Added \(addedCount) feeds."]

        if duplicateCount > 0 {
            lines.append(duplicateCount == 1
                ? "1 feed was already in your list."
                : "\(duplicateCount) feeds were already in your list.")
        }
        if invalidCount > 0 {
            lines.append(invalidCount == 1
                ? "1 entry had an invalid URL and was skipped."
                : "\(invalidCount) entries had invalid URLs and were skipped.")
        }
        if !failures.isEmpty {
            let shown = failures.prefix(5).joined(separator: "\n")
            let more = failures.count > 5 ? "\n…and \(failures.count - 5) more" : ""
            lines.append("\nThese feeds were added but couldn't load right now:\n\(shown)\(more)")
        }
        return lines.joined(separator: " ")
    }

    private func exportFeeds() {
        exportDocument = OPMLDocument(feeds: sortedFeeds.map { feed in
            OPMLFeed(title: feed.title, url: feed.url, folder: FeedSections.exportName(of: feed, folders: folders))
        })
    }

    /// Refreshes every feed. Returns how many loaded, or nil when another refresh was already running.
    @discardableResult
    private func refreshAllFeeds(showingFailures: Bool = true) async -> Int? {
        guard !isRefreshing else { return nil }
        isRefreshing = true
        errorMessage = nil
        defer { isRefreshing = false }

        let outcome = await refresh(feeds)
        if showingFailures, !outcome.failures.isEmpty {
            errorMessage = Self.refreshFailureText(outcome.failures)
        }
        return outcome.loaded
    }

    /// The alert text for feeds that failed to refresh: the first few, then a count of the rest.
    static func refreshFailureText(_ failures: [String]) -> String {
        let shown = failures.prefix(5).joined(separator: "\n")
        let rest = failures.count - 5
        guard rest > 0 else { return shown }
        return shown + "\n" + (rest == 1 ? "…and 1 more feed." : "…and \(rest) more feeds.")
    }

    /// Whether a refresh stopped because its task was cancelled, which is not a failure of the feed.
    static func isCancellation(_ error: Error) -> Bool {
        error is CancellationError || (error as? URLError)?.code == .cancelled
    }

    /// Refreshes the given feeds concurrently. `failures` holds one "Title: reason" line per failed feed;
    /// `loaded` counts the feeds that answered. A cancelled feed is in neither.
    private func refresh(_ feedsToRefresh: [Feed]) async -> (failures: [String], loaded: Int) {
        let targets = feedsToRefresh.compactMap { feed in
            URL(string: feed.url).map { (id: feed.persistentModelID, title: feed.title, url: $0) }
        }

        var failures: [String] = []
        var loaded = 0
        func record(_ result: (String, Error?)) {
            guard let error = result.1 else { loaded += 1; return }
            if !Self.isCancellation(error) { failures.append("\(result.0): \(friendlyMessage(for: error))") }
        }
        // Bounded so a large OPML import doesn't open hundreds of connections at once.
        let maxConcurrent = 6
        await withTaskGroup(of: (String, Error?).self) { group in
            var inFlight = 0
            for target in targets {
                if inFlight >= maxConcurrent, let result = await group.next() {
                    record(result)
                    inFlight -= 1
                }
                group.addTask { @MainActor in
                    do {
                        // A feed removed while it waited its turn is skipped.
                        guard let feed = liveFeed(target.id) else { return (target.title, nil) }
                        try await refreshFeed(feed, at: target.url)
                        return (target.title, nil)
                    } catch {
                        return (target.title, error)
                    }
                }
                inFlight += 1
            }
            for await result in group { record(result) }
        }
        return (failures, loaded)
    }

    private func refreshFeed(_ feed: Feed, at url: URL) async throws {
        let id = feed.persistentModelID
        // A feed not yet checked for podcast episodes is downloaded in full once, since
        // "not modified" would leave it unchecked.
        let unchecked = feed.isPodcast == nil
        let result = try await FeedFetcher.fetch(
            url: url,
            etag: unchecked ? nil : feed.etag,
            lastModified: unchecked ? nil : feed.lastModified
        )
        try Task.checkCancellation()
        // A feed removed while its download was in flight is not added back.
        guard let feed = liveFeed(id) else { return }
        switch result {
        case .notModified:
            feed.lastFetchedAt = Date()
            applyRetention(to: feed)
        case .fetched(let fetched):
            try apply(fetched, url: url, to: feed)
        }
        try modelContext.save()
    }

    /// The feed with this identifier, or nil once the user has removed it.
    private func liveFeed(_ id: PersistentIdentifier) -> Feed? {
        guard let feed: Feed = modelContext.registeredModel(for: id),
              !feed.isDeleted, feed.modelContext != nil else { return nil }
        return feed
    }

    /// Stores a downloaded feed, creating the `Feed` when `existingFeed` is nil. Does not save.
    private func apply(_ fetched: FetchedFeed, url: URL, to existingFeed: Feed?) throws {
        let feed: Feed
        if let existing = existingFeed {
            existing.keepImportedTitle(unlessItIs: fetched.parsed.title)
            existing.adoptPublisherTitle(fetched.parsed.title)
            feed = existing
        } else {
            feed = Feed(url: url.absoluteString, title: fetched.parsed.title)
            modelContext.insert(feed)
        }
        feed.lastFetchedAt = Date()
        feed.etag = fetched.etag
        feed.lastModified = fetched.lastModified
        // A download without entries says nothing about the feed's kind, so the last answer stands.
        feed.isPodcast = fetched.parsed.articles.isEmpty ? (feed.isPodcast ?? false) : fetched.parsed.isPodcast
        if existingFeed == nil {
            // A new feed has no folder; open the group it lands in so the feed just added is visible.
            var folded = collapsed
            folded.expand(section(of: feed).collapseID)
            collapsedFolders = folded.stored
        }

        FeedArticleMerger.merge(fetched.parsed.articles, into: feed, sourceURL: url, context: modelContext)
        applyRetention(to: feed)
    }

    private func applyRetention(to feed: Feed) {
        guard feed.retentionEnabled else { return }
        let excess = ReaderLibrary.excess(in: feed, limit: retention)
        if let selectedArticle, excess.contains(where: { $0 === selectedArticle }) { self.selectedArticle = nil }
        ReaderLibrary.trim(feed, limit: retention, context: modelContext)
    }

    private func refreshIfStale() async {
        guard refreshOnOpen, !feeds.isEmpty, !isRefreshing else { return }
        let now = Date().timeIntervalSince1970
        guard now - lastAutoRefresh > 15 * 60 else { return }
        // Failures stay quiet here: nobody asked for this refresh, and pulling to refresh shows them.
        // The time is recorded only when a feed loaded, so opening the app offline tries again next time.
        if let loaded = await refreshAllFeeds(showingFailures: false), loaded > 0 {
            lastAutoRefresh = now
        }
    }

    private func renameFeed() {
        if let feed = feedToRename, feed.rename(to: renameText) {
            do { try modelContext.save() } catch { modelContext.rollback(); errorMessage = error.localizedDescription }
        }
        feedToRename = nil
    }

    private func markVisibleAsRead() {
        for article in visibleArticles where !article.isRead { article.isRead = true }
        do { try modelContext.save() } catch { modelContext.rollback(); errorMessage = error.localizedDescription }
    }

    private func friendlyMessage(for error: Error) -> String {
        if let urlError = error as? URLError,
           urlError.code == .appTransportSecurityRequiresSecureConnection {
            return "iOS blocks insecure http:// connections. Use the https:// version of the feed URL."
        }
        return error.localizedDescription
    }

    /// The feed-list group a feed is shown under.
    private func section(of feed: Feed) -> FeedSection { FeedSections.section(of: feed, folders: folders) }

    /// The row and feeds of a built-in group. A group without feeds is listed unless the
    /// Show empty folders setting is off.
    @ViewBuilder
    private func builtInGroup(_ group: FeedSection) -> some View {
        let members = sortedFeeds.filter { section(of: $0) == group }
        if showEmptyFolders || !members.isEmpty {
            folderRow(group.builtInName ?? "", systemImage: group.systemImage, id: group.collapseID, feeds: members)
                .tag(group.filter)
            if !collapsed.contains(group.collapseID) {
                ForEach(members) { feed in feedRow(feed) }
            }
        }
    }

    /// The row and feeds of one of the user's folders. Kept out of `body` so the
    /// compiler checks the feed list in parts.
    @ViewBuilder
    private func userFolder(_ folder: FeedFolder) -> some View {
        let members = sortedFeeds.filter { section(of: $0) == .folder(folder.id) }
        if showEmptyFolders || !members.isEmpty {
            folderRow(folder.name, systemImage: "folder", id: folder.id, feeds: members)
                .tag(FeedFilter.folder(folder.id))
            if !collapsed.contains(folder.id) {
                ForEach(members) { feed in feedRow(feed).padding(.leading, 16) }
            }
        }
    }

    /// A folder's row: its name, the unread total of its feeds, and a button that hides or shows them.
    private func folderRow(_ name: String, systemImage: String, id: String, feeds members: [Feed]) -> some View {
        let isCollapsed = collapsed.contains(id)
        let unread = members.reduce(0) { $0 + (unreadCounts[$1.persistentModelID] ?? 0) }
        return HStack {
            Label(name, systemImage: systemImage)
            Spacer()
            if unread > 0 {
                Text("\(unread)").font(.caption).foregroundStyle(.secondary)
            }
            if !members.isEmpty {
                // Borderless, so tapping it folds the folder without selecting the row.
                Button {
                    toggleFolder(id, members: members)
                } label: {
                    Image(systemName: isCollapsed ? "chevron.right" : "chevron.down")
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(.secondary)
                        .frame(width: 28, height: 28)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.borderless)
                .accessibilityLabel(isCollapsed ? "Expand \(name)" : "Collapse \(name)")
                .accessibilityIdentifier("toggle-folder-\(name)")
            }
        }
    }

    private func toggleFolder(_ id: String, members: [Feed]) {
        var folded = collapsed
        folded.toggle(id)
        collapsedFolders = folded.stored
        // On iPad the selection stays on screen: a selected feed that is now hidden hands it to its folder.
        guard folded.contains(id), horizontalSizeClass == .regular,
              case .feed(let url) = feedFilter, let hidden = members.first(where: { $0.url == url }) else { return }
        feedFilter = section(of: hidden).filter
    }

    private func feedRow(_ feed: Feed) -> some View {
        HStack {
            VStack(alignment: .leading, spacing: 4) {
                Text(feed.title).font(.headline)
                Text(feed.url).font(.caption).foregroundStyle(.secondary).lineLimit(1)
                if let quietness = feed.quietness(days: quietFeedDays) {
                    QuietFeedLabel(quietness: quietness)
                }
            }
            Spacer()
            if let unread = unreadCounts[feed.persistentModelID], unread > 0 {
                Text("\(unread)").font(.caption).foregroundStyle(.secondary)
            }
        }
        .tag(FeedFilter.feed(feed.url))
        .contextMenu {
            Menu("Move to folder") {
                // Out of every folder: back to Unfiled, or to Podcasts or YouTube for such a feed.
                if let name = FeedSections.noFolderName(for: feed, folders: folders) {
                    Button(name) { move(feed, to: nil) }
                }
                ForEach(folders) { folder in Button(folder.name) { move(feed, to: folder.id) } }
            }
            Button("Rename…", systemImage: "pencil") { renameText = feed.title; feedToRename = feed }
            Button("Remove feed…", role: .destructive) { feedToDelete = feed }
        }
    }
    private func move(_ feed: Feed, to id: String?) {
        feed.folderID = id
        do { try modelContext.save() } catch { modelContext.rollback(); errorMessage = error.localizedDescription }
    }

}

#Preview {
    ContentView()
        .modelContainer(for: [Feed.self, Article.self, FeedFolder.self], inMemory: true)
}
