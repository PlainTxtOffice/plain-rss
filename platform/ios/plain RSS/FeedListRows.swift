import SwiftUI

struct ArticleRow: View {
    let article: Article
    var showsFeedTitle = false

    private var preview: String {
        article.summary
            .prefix(500)
            .split(whereSeparator: \.isWhitespace)
            .joined(separator: " ")
    }

    var body: some View {
        // An unread article has a dot and a bold title; a read one loses the dot and its title is dimmed,
        // so the state shows by shape and weight, not by color alone.
        HStack(alignment: .firstTextBaseline, spacing: 8) {
            Image(systemName: "circle.fill")
                .font(.caption2)
                .foregroundStyle(.tint)
                .opacity(article.isRead ? 0 : 1)
                .accessibilityHidden(true)
            details
        }
    }

    private var details: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack(alignment: .firstTextBaseline) {
                Text(article.title)
                    .font(.headline)
                    .fontWeight(article.isRead ? .regular : .semibold)
                    .foregroundStyle(article.isRead ? .secondary : .primary)
                    .accessibilityValue(article.isRead ? Text(verbatim: "") : Text("Unread"))
                if article.isStarred {
                    Image(systemName: "star.fill")
                        .font(.caption)
                        .foregroundStyle(.orange)
                }
            }

            HStack(spacing: 4) {
                if showsFeedTitle, let feedTitle = article.feed?.title {
                    Text(feedTitle)
                        .lineLimit(1)
                    if article.publishedAt != nil {
                        Text("·")
                    }
                }
                ArticleDateText(date: article.publishedAt)
            }
            .font(.caption)
            .foregroundStyle(.secondary)

            if !preview.isEmpty {
                Text(preview)
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                    .lineLimit(3)
                    .padding(.top, 2)
            }
        }
        .padding(.vertical, 4)
    }
}

/// The feed list's warning that a feed has stopped publishing, in words with an icon, not by color alone.
struct QuietFeedLabel: View {
    let quietness: FeedQuietness

    var body: some View {
        Label {
            switch quietness {
            case .noArticles:
                Text("No articles")
            case .since(let date):
                Text("No new articles since \(date, format: .dateTime.day().month(.abbreviated).year())")
            }
        } icon: {
            Image(systemName: "exclamationmark.triangle.fill").foregroundStyle(.orange)
        }
        .font(.caption)
        .foregroundStyle(.secondary)
        .accessibilityIdentifier("quietFeedWarning")
    }
}

struct ArticleDateText: View {
    let date: Date?
    @AppStorage("dateDisplay") private var display = DateDisplay.automatic.rawValue
    var body: some View {
        TimelineView(.periodic(from: .now, by: 60)) { timeline in
            Text((DateDisplay(rawValue: display) ?? .automatic).text(date, now: timeline.date))
        }
    }
}
