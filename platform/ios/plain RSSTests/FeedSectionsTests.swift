import Foundation
import Testing
@testable import Open_RSS

/// Covers the built-in Podcasts and YouTube groups: which feeds belong and how they are named.
struct FeedSectionsTests {
    private let youTubeURL = "https://www.youtube.com/feeds/videos.xml?channel_id=UC1234567890123456789012"
    private let showURL = "https://example.com/show.xml"
    private let blogURL = "https://example.com/blog.xml"

    private func section(
        _ url: String, podcast: Bool?, folderID: String? = nil, folders: [FeedSections.Folder] = []
    ) -> FeedSection {
        FeedSections.section(url: url, isPodcast: podcast, folderID: folderID, folders: folders)
    }

    @Test func feedsInNoFolderGoToTheirBuiltInGroup() {
        #expect(section(showURL, podcast: true) == .podcasts)
        #expect(section(youTubeURL, podcast: false) == .youTube)
        #expect(section(blogURL, podcast: false) == .unfiled)
        // Not yet checked for episodes, and a folder that no longer exists.
        #expect(section(blogURL, podcast: nil, folderID: "gone") == .unfiled)
    }

    @Test func aFeedInAFolderStaysThere() {
        let folders: [FeedSections.Folder] = [("f1", "Listening")]
        #expect(section(showURL, podcast: true, folderID: "f1", folders: folders) == .folder("f1"))
        #expect(FeedSections.exportName(url: showURL, isPodcast: true, folderID: "f1", folders: folders) == "Listening")
    }

    @Test func aFolderNamedLikeAGroupTakesTheGroupsPlace() {
        let folders: [FeedSections.Folder] = [("p", "podcasts")]
        #expect(section(showURL, podcast: true, folders: folders) == .folder("p"))
        #expect(section(youTubeURL, podcast: false, folders: folders) == .youTube)
        #expect(section(blogURL, podcast: false, folders: folders) == .unfiled)
        #expect(FeedSections.exportName(url: showURL, isPodcast: true, folderID: nil, folders: folders) == "podcasts")
    }

    @Test func exportNamesTheBuiltInGroups() {
        #expect(FeedSections.exportName(url: showURL, isPodcast: true, folderID: nil, folders: []) == "Podcasts")
        #expect(FeedSections.exportName(url: youTubeURL, isPodcast: false, folderID: nil, folders: []) == "YouTube")
        #expect(FeedSections.exportName(url: blogURL, isPodcast: false, folderID: nil, folders: []) == nil)
    }

    @Test func groupsHaveTheirOwnCollapseKeys() {
        #expect(FeedSection.unfiled.collapseID == "unfiled")
        #expect(FeedSection.podcasts.collapseID == "podcasts")
        #expect(FeedSection.youTube.collapseID == "youtube")
        #expect(FeedSection.folder("abc").collapseID == "abc")
    }

    @Test func youTubeFeedAddressIsRecognised() {
        #expect(YouTubeAddress.isFeed(youTubeURL))
        #expect(YouTubeAddress.isFeed("https://www.youtube.com/feeds/videos.xml?playlist_id=PL1"))
        #expect(!YouTubeAddress.isFeed("https://www.youtube.com/@name"))
        #expect(!YouTubeAddress.isFeed("https://example.com/feeds/videos.xml"))
    }

    @Test func episodesAreAudioOrVideoAttachments() {
        #expect(PodcastFeeds.isEpisode(url: "https://cdn.example.com/e", type: "audio/mpeg"))
        #expect(PodcastFeeds.isEpisode(url: "https://cdn.example.com/e", type: "Video/MP4"))
        #expect(PodcastFeeds.isEpisode(url: "https://cdn.example.com/e.MP3?x=1", type: nil))
        #expect(PodcastFeeds.isEpisode(url: "https://cdn.example.com/e.m4a", type: "application/octet-stream"))
        #expect(!PodcastFeeds.isEpisode(url: "https://cdn.example.com/cover.jpg", type: "image/jpeg"))
        #expect(!PodcastFeeds.isEpisode(url: "https://cdn.example.com/e.mp3", type: "application/pdf"))
        #expect(!PodcastFeeds.isEpisode(url: "https://cdn.example.com/paper", type: nil))

        #expect(PodcastFeeds.isPodcast(episodeCount: 1, entryCount: 2))
        #expect(!PodcastFeeds.isPodcast(episodeCount: 1, entryCount: 3))
        #expect(!PodcastFeeds.isPodcast(episodeCount: 0, entryCount: 0))
    }

    @Test func parserMarksAFeedOfEpisodesAsAPodcast() throws {
        func parsed(_ items: String) throws -> ParsedFeed {
            let xml = "<rss version=\"2.0\"><channel><title>T</title>\(items)</channel></rss>"
            return try RSSFeedParser.parse(data: Data(xml.utf8), sourceURL: URL(string: "https://example.com/feed")!)
        }
        let episode = "<item><title>E</title>"
            + "<enclosure url=\"https://cdn.example.com/e.mp3\" type=\"audio/mpeg\"/></item>"
        let post = "<item><title>P</title><link>https://example.com/p</link></item>"

        #expect(try parsed(episode + episode + post).isPodcast)
        #expect(try !parsed(episode + post + post).isPodcast)
        #expect(try !parsed(post).isPodcast)
        #expect(try !parsed("").isPodcast)
    }

    @Test @MainActor func groupNamesAreReservedForNewFolders() {
        #expect(ReaderLibrary.folderName("podcasts", folders: []) == nil)
        #expect(ReaderLibrary.folderName("YouTube", folders: []) == nil)
        // A folder that already has the name can be saved without changing it.
        let existing = FeedFolder(name: "Podcasts")
        #expect(ReaderLibrary.folderName("Podcasts", excluding: existing.id, folders: [existing]) == "Podcasts")
    }
}
