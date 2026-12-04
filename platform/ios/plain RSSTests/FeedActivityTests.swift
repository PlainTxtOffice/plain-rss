import Foundation
import SwiftData
import Testing
@testable import Open_RSS

@MainActor
struct FeedActivityTests {
    private let now = Date(timeIntervalSince1970: 1_800_000_000)
    private func daysAgo(_ days: Double) -> Date { now.addingTimeInterval(-days * 86_400) }

    @Test func newestArticleUsesPublicationDateThenFirstSeen() {
        let dated = (publishedAt: Optional(daysAgo(40)), fetchedAt: daysAgo(1))
        let undated = (publishedAt: Date?.none, fetchedAt: daysAgo(10))
        #expect(FeedActivity.newestArticleDate([dated, undated]) == daysAgo(10))
        #expect(FeedActivity.newestArticleDate([dated]) == daysAgo(40))
        #expect(FeedActivity.newestArticleDate([]) == nil)
    }

    @Test func warnsOnlyAfterTheChosenTime() {
        let fetched = daysAgo(0)
        #expect(FeedActivity.quietness(newestArticle: daysAgo(89), lastFetchedAt: fetched, now: now, days: 90) == nil)
        #expect(FeedActivity.quietness(newestArticle: daysAgo(91), lastFetchedAt: fetched, now: now, days: 90)
            == .since(daysAgo(91)))
        #expect(FeedActivity.quietness(newestArticle: daysAgo(91), lastFetchedAt: fetched, now: now, days: 365) == nil)
    }

    @Test func offNeverLoadedAndEmptyFeeds() {
        #expect(FeedActivity.quietness(newestArticle: daysAgo(500), lastFetchedAt: now, now: now, days: 0) == nil)
        // A feed that never loaded already shows a refresh error.
        #expect(FeedActivity.quietness(newestArticle: nil, lastFetchedAt: nil, now: now, days: 30) == nil)
        #expect(FeedActivity.quietness(newestArticle: nil, lastFetchedAt: now, now: now, days: 30) == .noArticles)
    }

    @Test func feedReadsItsStoredArticles() throws {
        let storage = try ModelContainer(for: Feed.self, Article.self, FeedFolder.self,
                                         configurations: ModelConfiguration(isStoredInMemoryOnly: true))
        let context = storage.mainContext
        let feed = Feed(url: "https://fixture.invalid/feed", title: "Fixture")
        context.insert(feed)
        feed.lastFetchedAt = now
        let old = Article(guid: "old", title: "Old", publishedAt: daysAgo(200))
        let older = Article(guid: "older", title: "Older", publishedAt: daysAgo(300))
        old.feed = feed
        older.feed = feed
        context.insert(old)
        context.insert(older)
        try context.save()

        #expect(feed.quietness(now: now, days: 180) == .since(daysAgo(200)))
        #expect(feed.quietness(now: now, days: 365) == nil)
        #expect(feed.quietness(now: now, days: QuietFeedWarning.off.rawValue) == nil)
    }
}
