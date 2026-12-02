import Foundation
import SwiftData
import Testing
@testable import Open_RSS

@MainActor
struct FeedEdgeCaseTests {
    private func parse(_ xml: String) throws -> ParsedFeed {
        try RSSFeedParser.parse(data: Data(xml.utf8), sourceURL: URL(string: "https://example.com/feed")!)
    }

    @Test func atomSourceDoesNotReplaceTheEntrysOwnFields() throws {
        let feed = try parse("""
        <feed xmlns="http://www.w3.org/2005/Atom"><title>Planet</title>
          <entry><title>First post</title><id>entry-1</id>
            <link href="https://example.com/first"/>
            <published>2024-01-01T00:00:00Z</published>
            <author><name>Ann</name><uri>https://example.com/ann</uri></author>
            <source><title>Ann's Blog</title><id>blog-a</id>
              <link href="https://example.com/blog"/><updated>2020-01-01T00:00:00Z</updated></source>
          </entry>
          <entry><title>Second post</title><id>entry-2</id>
            <source><title>Ann's Blog</title><id>blog-a</id></source>
          </entry>
        </feed>
        """)
        #expect(feed.title == "Planet")
        #expect(feed.articles.map(\.title) == ["First post", "Second post"])
        #expect(feed.articles.map(\.guid) == ["entry-1", "entry-2"])
        #expect(feed.articles[0].link == "https://example.com/first")
        #expect(feed.articles[0].publishedAt == ISO8601DateFormatter().date(from: "2024-01-01T00:00:00Z"))
        #expect(feed.articles[1].publishedAt == nil)
    }

    @Test func rssSourceAndAuthorLeaveTheItemAlone() throws {
        let feed = try parse("""
        <rss version="2.0"><channel><title>Feed</title>
          <item><title>Item</title><guid>g1</guid><link>https://example.com/item</link>
            <author>ann@example.com (Ann)</author>
            <source url="https://example.com/other.xml">Other Feed</source>
            <description>Body</description></item>
        </channel></rss>
        """)
        #expect(feed.articles.count == 1)
        #expect(feed.articles[0].title == "Item")
        #expect(feed.articles[0].guid == "g1")
        #expect(feed.articles[0].link == "https://example.com/item")
        #expect(feed.articles[0].summary == "Body")
    }

    @Test func atomXHTMLContentKeepsItsBody() throws {
        let feed = try parse("""
        <feed xmlns="http://www.w3.org/2005/Atom"><title>F</title>
          <entry><id>1</id>
            <title type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml">A <em>bold</em> title</div></title>
            <content type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml">
              <p>Fish &amp; chips, 1 &lt; 2.<br/>See <a href="https://example.com/a?x=1&amp;y=2">the page</a>.</p>
            </div></content>
          </entry>
          <entry><id>2</id><title>Prefixed</title>
            <content type="xhtml" xmlns:x="http://www.w3.org/1999/xhtml"><x:div><x:p>Second body</x:p></x:div></content>
          </entry>
        </feed>
        """)
        let first = feed.articles[0]
        #expect(first.title == "A bold title")
        #expect(first.summary == "Fish & chips, 1 < 2. See the page.")
        let html = try #require(first.contentHTML)
        #expect(html.hasPrefix("<div>"))
        #expect(html.hasSuffix("</div>"))
        #expect(html.contains("<p>Fish &amp; chips, 1 &lt; 2.<br>See "))
        #expect(html.contains("<a href=\"https://example.com/a?x=1&amp;y=2\">the page</a>."))
        #expect(!html.contains("xmlns"))
        #expect(!html.contains("</br>"))
        #expect(feed.articles[1].title == "Prefixed")
        #expect(feed.articles[1].contentHTML == "<div><p>Second body</p></div>")
    }

    @Test func textAndHTMLContentAreUnchanged() throws {
        let feed = try parse("""
        <feed xmlns="http://www.w3.org/2005/Atom"><title>F</title>
          <entry><id>1</id><title type="html">Tom &amp;amp; Jerry</title>
            <content type="html">&lt;p&gt;Escaped body&lt;/p&gt;</content></entry>
        </feed>
        """)
        #expect(feed.articles[0].title == "Tom & Jerry")
        #expect(feed.articles[0].contentHTML == "<p>Escaped body</p>")
    }

    @Test func newUndatedArticleSurvivesRetention() throws {
        let storage = try ModelContainer(for: Feed.self, Article.self, FeedFolder.self,
                                         configurations: ModelConfiguration(isStoredInMemoryOnly: true))
        let context = storage.mainContext
        let feed = Feed(url: "https://fixture.invalid/undated", title: "Undated")
        context.insert(feed)
        let url = URL(string: feed.url)!
        let stored = (0..<5).map { ParsedArticle(title: "Old \($0)", guid: "b\($0)") }
        FeedArticleMerger.merge(stored, into: feed, sourceURL: url, context: context)
        ReaderLibrary.trim(feed, limit: 5, context: context)
        try context.save()
        #expect(feed.articles.count == 5)

        // The publisher adds an article at the top whose GUID sorts after every stored one.
        let listing = [ParsedArticle(title: "New", guid: "z9")] + stored
        for _ in 0..<3 {
            FeedArticleMerger.merge(listing, into: feed, sourceURL: url, context: context)
            ReaderLibrary.trim(feed, limit: 5, context: context)
            try context.save()
            #expect(Set(feed.articles.map(\.guid)) == ["z9", "b0", "b1", "b2", "b3"])
        }
        #expect(ReaderLibrary.articles(feed.articles).first?.guid == "z9")
    }

    // MARK: Addresses

    @Test func feedAddressesAreStoredAsHTTPS() {
        #expect(FeedAddress.url(from: "  example.com/feed.xml ")?.absoluteString == "https://example.com/feed.xml")
        #expect(FeedAddress.url(from: "http://Example.COM/Feed")?.absoluteString == "https://example.com/Feed")
        #expect(FeedAddress.url(from: "http://example.com:80/a")?.absoluteString == "https://example.com/a")
        #expect(FeedAddress.url(from: "https://example.com:8443/a?b=C")?.absoluteString == "https://example.com:8443/a?b=C")
        #expect(FeedAddress.url(from: "http://203.0.113.7/feed")?.absoluteString == "https://203.0.113.7/feed")
        #expect(FeedAddress.url(from: "ftp://example.com/feed") == nil)
        #expect(FeedAddress.url(from: "https:///feed") == nil)
        #expect(FeedAddress.url(from: "   ") == nil)
    }

    @Test func plainHTTPIsNeverLoadable() throws {
        #expect(ReaderURL.isSecure(try #require(URL(string: "https://example.com/a"))))
        #expect(!ReaderURL.isSecure(try #require(URL(string: "http://example.com/a"))))
        #expect(!ReaderURL.isSecure(try #require(URL(string: "http://192.168.1.20/a"))))
        #expect(!ReaderURL.isSecure(try #require(URL(string: "http://printer.local/a"))))
        // Debug builds only: the tests' own server on this device.
        let loopback = try #require(URL(string: "http://127.0.0.1:8080/a"))
        #expect(ReaderURL.isSecure(loopback))
        #expect(ReaderURL.secured(loopback) == loopback)
    }

    @Test func readerLoadsHTTPImagesOverHTTPS() throws {
        let input = ReaderInput(title: "T", metadata: "", body: "<img src=\"http://example.com/a.png\" alt=\"A\">",
                                baseURL: nil, allowsImages: true)
        let document = ReaderSanitizer.document(input)
        #expect(document.images.values.map(\.absoluteString) == ["https://example.com/a.png"])
    }

    @Test func discoveryReadsUnquotedAttributes() throws {
        let html = "<html><head><link rel=alternate type=application/rss+xml href=/feed.xml></head></html>"
        let found = FeedDiscovery.feedURL(in: Data(html.utf8), pageURL: try #require(URL(string: "https://example.com/blog/")))
        #expect(found?.absoluteString == "https://example.com/feed.xml")
    }

    // MARK: Reader

    @Test func selfClosingBlockedTagDoesNotHideTheRest() {
        func html(_ body: String) -> String {
            ReaderSanitizer.document(ReaderInput(title: "T", metadata: "", body: body, baseURL: nil, allowsImages: false)).html
        }
        let page = html("<p>Before</p><iframe src=\"https://example.com/x\" /><video/><p>After</p>")
        #expect(page.contains("<p>Before</p>"))
        #expect(page.contains("<p>After</p>"))
        // A script's source stays hidden even when its opening tag is written as self-closing.
        let script = html("<script src=\"x.js\" />var hidden = 1;</script><p>Shown</p>")
        #expect(!script.contains("hidden"))
        #expect(script.contains("<p>Shown</p>"))
        // An element that is opened and closed normally still hides its content.
        let frame = html("<iframe>inside</iframe><p>Shown</p>")
        #expect(!frame.contains("inside"))
        #expect(frame.contains("<p>Shown</p>"))
    }

    // MARK: Parser

    @Test func parsesShortISODates() throws {
        let midnight = try #require(ISO8601DateFormatter().date(from: "2026-11-30T00:00:00Z"))
        let quarterPast = try #require(ISO8601DateFormatter().date(from: "2026-11-30T10:15:00Z"))
        #expect(RSSDateParser.parse("2026-11-30") == midnight)
        #expect(RSSDateParser.parse("2026-11-30T10:15Z") == quarterPast)
        #expect(RSSDateParser.parse("2026-11-30T10:15:00") == quarterPast)
        #expect(RSSDateParser.parse("2026-11-30T12:15+02:00") == quarterPast)
        #expect(RSSDateParser.parse("yesterday") == nil)
    }

    @Test func blankLinesBeforeTheDeclarationAreAccepted() throws {
        let feed = try parse("""
        \n\n  <?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0"><channel><title>Feed</title><item><title>Item</title></item></channel></rss>
        """)
        #expect(feed.title == "Feed")
        #expect(feed.articles.count == 1)
    }

    @Test func brokenFeedGivesAReadableError() {
        #expect(throws: RSSParserError.self) {
            try parse("<rss><channel><title>Feed</title><item><title>Unclosed</channel></rss>")
        }
        #expect(RSSParserError.invalidFeed.errorDescription == "The feed could not be parsed.")
    }

    // MARK: Refresh messages

    @Test func refreshFailuresAreSummarised() {
        let failures = (1...7).map { "Feed \($0): offline" }
        #expect(ContentView.refreshFailureText(Array(failures.prefix(2))) == "Feed 1: offline\nFeed 2: offline")
        #expect(ContentView.refreshFailureText(Array(failures.prefix(6))).hasSuffix("Feed 5: offline\n…and 1 more feed."))
        let text = ContentView.refreshFailureText(failures)
        #expect(text.hasSuffix("…and 2 more feeds."))
        #expect(!text.contains("Feed 6"))
    }

    @Test func cancellationIsNotAFeedFailure() {
        #expect(ContentView.isCancellation(CancellationError()))
        #expect(ContentView.isCancellation(URLError(.cancelled)))
        #expect(!ContentView.isCancellation(URLError(.notConnectedToInternet)))
    }

    // MARK: Imported titles

    @Test func importedNameSurvivesTheFirstRefresh() {
        let renamed = Feed(url: "https://example.com/feed", title: "My Name For It")
        renamed.keepImportedTitle(unlessItIs: "Publisher")
        renamed.adoptPublisherTitle("Publisher")
        #expect(renamed.title == "My Name For It")
        #expect(renamed.hasCustomTitle)

        // The same name as the publisher's is not a choice, so later publisher renames still apply.
        let same = Feed(url: "https://example.com/same", title: "Publisher")
        same.keepImportedTitle(unlessItIs: "Publisher")
        #expect(!same.hasCustomTitle)

        // An OPML entry without a title is listed under its address until the feed loads.
        let untitled = Feed(url: "https://example.com/untitled", title: "https://example.com/untitled")
        untitled.keepImportedTitle(unlessItIs: "Publisher")
        untitled.adoptPublisherTitle("Publisher")
        #expect(untitled.title == "Publisher")

        // A feed that has loaded before follows the publisher.
        let loaded = Feed(url: "https://example.com/loaded", title: "Old Publisher Name")
        loaded.lastFetchedAt = Date()
        loaded.keepImportedTitle(unlessItIs: "New Publisher Name")
        loaded.adoptPublisherTitle("New Publisher Name")
        #expect(loaded.title == "New Publisher Name")
    }

    // MARK: Settings

    @Test func settingsShowTheVersionAndBuild() {
        #expect(AppVersion.text(version: "1.1.1", build: "5") == "1.1.1 (5)")
        #expect(AppVersion.text(version: "1.1.1", build: nil) == "1.1.1")
        #expect(AppVersion.text(version: nil, build: "5") == "Unknown")
        #expect(AppVersion.current.contains("("))
    }
}
