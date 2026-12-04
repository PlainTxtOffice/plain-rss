import Foundation

/// How long a feed may go without a new article before the feed list warns that it has gone quiet.
nonisolated enum QuietFeedWarning: Int, CaseIterable {
    case off = 0
    case oneMonth = 30
    case threeMonths = 90
    case sixMonths = 180
    case oneYear = 365

    static let defaultDays = QuietFeedWarning.threeMonths.rawValue

    var label: String {
        switch self {
        case .off: return String(localized: "Off")
        case .oneMonth: return String(localized: "After 1 month")
        case .threeMonths: return String(localized: "After 3 months")
        case .sixMonths: return String(localized: "After 6 months")
        case .oneYear: return String(localized: "After 1 year")
        }
    }
}

/// Why a feed counts as quiet.
nonisolated enum FeedQuietness: Equatable {
    /// The feed loaded but lists no articles.
    case noArticles
    /// The newest article appeared on this date, longer ago than the warning allows.
    case since(Date)
}

/// Works out whether a feed has stopped publishing, from the articles the app has kept.
nonisolated enum FeedActivity {
    /// When the newest article appeared: its publication date, or for an undated article the time
    /// the app first saw it.
    static func newestArticleDate(_ articles: [(publishedAt: Date?, fetchedAt: Date)]) -> Date? {
        articles.map { $0.publishedAt ?? $0.fetchedAt }.max()
    }

    /// Whether to warn about a feed. A feed that has never loaded gets no warning, because the refresh
    /// error already covers it; `days` of zero turns the warning off.
    static func quietness(newestArticle: Date?, lastFetchedAt: Date?, now: Date, days: Int) -> FeedQuietness? {
        guard days > 0, lastFetchedAt != nil else { return nil }
        guard let newestArticle else { return .noArticles }
        let limit = TimeInterval(days) * 24 * 60 * 60
        return now.timeIntervalSince(newestArticle) > limit ? .since(newestArticle) : nil
    }
}

extension Feed {
    /// Whether the feed list should warn that this feed has gone quiet.
    func quietness(now: Date = Date(), days: Int) -> FeedQuietness? {
        guard days > 0 else { return nil }
        let newest = FeedActivity.newestArticleDate(articles.map { ($0.publishedAt, $0.fetchedAt) })
        return FeedActivity.quietness(newestArticle: newest, lastFetchedAt: lastFetchedAt, now: now, days: days)
    }
}
