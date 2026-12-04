import SwiftData
import SwiftUI

struct ArticleDetailView: View {
    @Bindable var article: Article
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage("dateDisplay") private var dateDisplay = DateDisplay.automatic.rawValue
    @State private var imagePermissionFor: PersistentIdentifier?
    @State private var consentRequestedFor: PersistentIdentifier?
    @State private var showingImageNotice = false

    /// When this article was opened. The relative date is worked out from it, so the text cannot change
    /// while the article is on screen; a change would reload the reader and lose the reading position.
    @State private var openedAt = Date()

    /// A feed may give the article's address relative to its own.
    private var originalURL: URL? {
        article.link.flatMap { ReaderURL.allowed($0, relativeTo: article.feed.flatMap { URL(string: $0.url) }) }
    }
    private var imagesAllowed: Bool { imagePermissionFor == article.persistentModelID }
    private var input: ReaderInput {
        ReaderInput(title: article.title,
                    metadata: [article.feed?.title, (DateDisplay(rawValue: dateDisplay) ?? .automatic).text(article.publishedAt, now: openedAt)].compactMap { $0 }.joined(separator: " · "),
                    body: article.contentHTML ?? "<p>\(ReaderSanitizer.escaped(article.summary))</p>",
                    baseURL: originalURL ?? article.feed.flatMap { ReaderURL.allowed($0.url) },
                    allowsImages: imagesAllowed)
    }
    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Text(imagesAllowed ? "Images enabled for this article" : "Remote images are off")
                    .font(.footnote).foregroundStyle(.secondary)
                Spacer()
                Button(imagesAllowed ? "Hide images" : "Load images") {
                    if imagesAllowed { imagePermissionFor = nil }
                    else { consentRequestedFor = article.persistentModelID; showingImageNotice = true }
                }.font(.footnote)
            }.padding()
            PrivateArticleWebView(input: input).id(article.persistentModelID)
        }
        .navigationTitle(article.feed?.title ?? "")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItemGroup(placement: .topBarTrailing) {
                Button { article.isStarred.toggle() } label: {
                    Label(article.isStarred ? "Unstar" : "Star", systemImage: article.isStarred ? "star.fill" : "star")
                }.tint(.orange)
                if let originalURL {
                    Link(destination: originalURL) {
                        if YouTubeAddress.isVideo(originalURL) {
                            Label("Watch video", systemImage: "play.rectangle")
                        } else {
                            Label("Open full article", systemImage: "safari")
                        }
                    }
                }
            }
        }
        .alert("Load this article’s images?", isPresented: $showingImageNotice) {
            Button("Load images") {
                if consentRequestedFor == article.persistentModelID { imagePermissionFor = article.persistentModelID }
            }
            Button("Cancel", role: .cancel) {}
        } message: {
            Text("Image servers can see your IP address. Images load for this article only, and scripts stay blocked.")
        }
        .onAppear {
            article.isRead = true; imagePermissionFor = nil; consentRequestedFor = nil; showingImageNotice = false
        }
        .onChange(of: article.persistentModelID) { _, _ in
            // The split view on iPad keeps this view when the selection changes, so onAppear runs only once.
            article.isRead = true
            openedAt = Date()
            imagePermissionFor = nil; consentRequestedFor = nil; showingImageNotice = false
        }
        .onChange(of: scenePhase) { _, phase in
            if phase != .active { imagePermissionFor = nil; showingImageNotice = false }
        }
        .onDisappear { imagePermissionFor = nil; showingImageNotice = false }
    }
}
