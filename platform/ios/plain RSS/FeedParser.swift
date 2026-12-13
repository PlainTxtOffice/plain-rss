import Foundation

// MARK: - Feed Parser

nonisolated struct ParsedFeed {
    var title: String
    var articles: [ParsedArticle]
    /// True when most entries carry an audio or video attachment, as podcast episodes do.
    var isPodcast = false
}

nonisolated struct ParsedArticle {
    var title: String = "Untitled Article"
    var link: String?
    var summary: String = ""
    var contentHTML: String?
    var publishedAt: Date?
    var guid: String?
}

nonisolated final class RSSFeedParser: NSObject, XMLParserDelegate {
    private var feedTitle = "Untitled Feed"
    private var articles: [ParsedArticle] = []
    private var currentElement = ""
    private var currentText = ""
    private var currentItem: ParsedArticle?
    private var isInsideItem = false
    private var isInsideChannel = false
    private var nonItemDepth = 0
    private var hasFeedTitle = false
    private var sawFeedRoot = false
    private var currentLinkIsAlternate = false
    private var hasPrimaryDate = false
    private var mediaDescription: String?
    private var mediaThumbnail: String?
    private var enclosure: (url: String, type: String?)?
    /// How many entries carry an audio or video attachment.
    private var episodeCount = 0
    /// Depth inside an entry's `source`, `author` or `contributor`, whose fields describe something other than the entry.
    private var itemNestedDepth = 0
    /// Markup collected from an Atom `type="xhtml"` element, whose content is child elements rather than text.
    private var xhtml: (depth: Int, markup: String)?
    private var textIsXHTML = false

    private static let nestedItemElements: Set<String> = ["source", "author", "contributor"]
    private static let xhtmlElements: Set<String> = ["title", "summary", "content"]
    private static let voidElements: Set<String> = ["area", "br", "col", "embed", "hr", "img", "input", "source", "track", "wbr"]

    static func parse(data: Data, sourceURL: URL) throws -> ParsedFeed {
        let delegate = RSSFeedParser()

        // Blank lines before the XML declaration are a common publishing slip that XMLParser rejects.
        let whitespace: Set<UInt8> = [0x20, 0x09, 0x0A, 0x0D]
        let parser = XMLParser(data: Data(data.drop(while: whitespace.contains)))
        parser.delegate = delegate

        // The parser's own error is a code number, which tells a reader nothing.
        guard parser.parse() else {
            throw RSSParserError.invalidFeed
        }
        guard delegate.sawFeedRoot else {
            throw RSSParserError.invalidFeed
        }

        return ParsedFeed(
            title: delegate.feedTitle,
            articles: delegate.articles,
            isPodcast: PodcastFeeds.isPodcast(episodeCount: delegate.episodeCount, entryCount: delegate.articles.count)
        )
    }

    func parser(
        _ parser: XMLParser,
        didStartElement elementName: String,
        namespaceURI: String?,
        qualifiedName qName: String?,
        attributes attributeDict: [String: String] = [:]
    ) {
        if let capture = xhtml {
            xhtml = (capture.depth + 1, capture.markup + Self.openTag(elementName, attributes: attributeDict))
            return
        }

        currentElement = elementName.lowercased()
        currentText = ""

        if isInsideItem, skipsInsideItem(attributes: attributeDict) { return }

        switch currentElement {
        case "rss", "feed", "rdf:rdf":
            sawFeedRoot = true
            if currentElement == "feed" { isInsideChannel = true }
        case "channel":
            isInsideChannel = true
        case "item", "entry":
            startItem()
        case "enclosure":
            // RSS attachment, such as a podcast episode's audio file.
            if isInsideItem, enclosure == nil, let url = attributeDict["url"], !url.isEmpty {
                enclosure = (url, attributeDict["type"])
            }
        case "media:thumbnail":
            if isInsideItem, mediaThumbnail == nil, let url = attributeDict["url"], !url.isEmpty {
                mediaThumbnail = url
            }
        case "image", "textinput", "author", "source", "contributor":
            if !isInsideItem { nonItemDepth += 1 }
        case "link":
            if isInsideItem, let href = attributeDict["href"] { startLink(href, attributes: attributeDict) }
        default:
            break
        }
    }

    /// Tracks an element that opens inside an entry. Returns true when the element is handled here and the
    /// caller should go no further: a field of the entry's source or author, or the start of xhtml markup.
    private func skipsInsideItem(attributes: [String: String]) -> Bool {
        if Self.nestedItemElements.contains(currentElement) {
            itemNestedDepth += 1
            return false
        }
        if itemNestedDepth > 0 { return true }
        if Self.xhtmlElements.contains(currentElement), attributes["type"]?.lowercased() == "xhtml" {
            xhtml = (0, "")
            return true
        }
        return false
    }

    /// Starts a new `item` or `entry`, forgetting everything about the previous one.
    private func startItem() {
        isInsideItem = true
        currentItem = ParsedArticle()
        currentLinkIsAlternate = false
        hasPrimaryDate = false
        itemNestedDepth = 0
        mediaDescription = nil
        mediaThumbnail = nil
        enclosure = nil
    }

    /// Atom entries can carry several links; only the alternate one is the article page.
    private func startLink(_ href: String, attributes: [String: String]) {
        let rel = (attributes["rel"] ?? "alternate").lowercased()
        if rel == "alternate", !currentLinkIsAlternate {
            currentItem?.link = href
            currentLinkIsAlternate = true
        } else if rel == "enclosure" {
            if enclosure == nil, !href.isEmpty { enclosure = (href, attributes["type"]) }
        } else if currentItem?.link == nil, rel != "self" {
            currentItem?.link = href
        }
    }

    func parser(_ parser: XMLParser, foundCharacters string: String) {
        append(string)
    }

    func parser(_ parser: XMLParser, foundCDATA CDATABlock: Data) {
        if let string = String(data: CDATABlock, encoding: .utf8) {
            append(string)
        }
    }

    private func append(_ string: String) {
        if let capture = xhtml {
            // The XML parser has already decoded the text, so it is escaped again to stay text in the markup.
            xhtml = (capture.depth, capture.markup + string.htmlEscaped)
        } else {
            currentText += string
        }
    }

    private static func openTag(_ elementName: String, attributes: [String: String]) -> String {
        var tag = "<" + localName(elementName)
        for (name, value) in attributes.sorted(by: { $0.key < $1.key }) where !name.lowercased().hasPrefix("xmlns") {
            tag += " \(localName(name))=\"\(value.htmlEscaped)\""
        }
        return tag + ">"
    }

    /// `xhtml:div` and `div` are the same element to the reader.
    private static func localName(_ name: String) -> String {
        name.split(separator: ":").last.map { $0.lowercased() } ?? name.lowercased()
    }

    func parser(
        _ parser: XMLParser,
        didEndElement elementName: String,
        namespaceURI: String?,
        qualifiedName qName: String?
    ) {
        if let capture = xhtml {
            if capture.depth > 0 {
                let name = Self.localName(elementName)
                xhtml = (capture.depth - 1, capture.markup + (Self.voidElements.contains(name) ? "" : "</\(name)>"))
                return
            }
            currentText = capture.markup
            textIsXHTML = true
            xhtml = nil
        }
        defer { textIsXHTML = false }

        let element = elementName.lowercased()
        let text = currentText.trimmingCharacters(in: .whitespacesAndNewlines)

        if isInsideItem {
            if Self.nestedItemElements.contains(element) {
                if itemNestedDepth > 0 { itemNestedDepth -= 1 }
            } else if itemNestedDepth == 0 {
                applyArticleText(text, for: element)
            }
        } else if isInsideChannel, element == "title", !text.isEmpty, nonItemDepth == 0, !hasFeedTitle {
            feedTitle = text.htmlDecoded
            hasFeedTitle = true
        }

        switch element {
        case "image", "textinput", "author", "source", "contributor":
            if !isInsideItem, nonItemDepth > 0 { nonItemDepth -= 1 }
        case "item", "entry":
            if var item = currentItem {
                // Media RSS fills in only when the entry has no content of its own, as in YouTube feeds.
                if item.contentHTML == nil {
                    item.contentHTML = MediaEntryContent.html(description: mediaDescription, thumbnail: mediaThumbnail)
                    if item.summary.isEmpty, let mediaDescription {
                        item.summary = mediaDescription.collapsingWhitespace
                    }
                }
                if let enclosure, PodcastFeeds.isEpisode(url: enclosure.url, type: enclosure.type) {
                    episodeCount += 1
                }
                if let enclosure, let link = MediaEntryContent.enclosureHTML(url: enclosure.url, type: enclosure.type) {
                    // First, so a long description never hides the way to play the episode.
                    item.contentHTML = link + (item.contentHTML ?? "")
                }
                articles.append(item)
            }
            currentItem = nil
            isInsideItem = false
        case "channel", "feed":
            isInsideChannel = false
        default:
            break
        }

        currentText = ""
    }

    private func applyArticleText(_ text: String, for element: String) {
        guard !text.isEmpty else { return }

        switch element {
        case "title":
            // An xhtml title arrives as markup; a title is shown as plain text.
            currentItem?.title = textIsXHTML ? text.strippingHTML.htmlDecoded.collapsingWhitespace : text.htmlDecoded
        case "link":
            if currentItem?.link == nil {
                currentItem?.link = text
            }
        case "guid", "id":
            currentItem?.guid = text
        case "description", "summary", "content", "content:encoded":
            let plain = text.strippingHTML.htmlDecoded.collapsingWhitespace
            if let summary = currentItem?.summary, plain.separatesWordsBetter(than: summary) {
                currentItem?.summary = plain
            }
            // Full content beats a teaser, whichever order the feed lists them in.
            if element == "content" || element == "content:encoded" || currentItem?.contentHTML == nil {
                currentItem?.contentHTML = text
            }
        case "media:description":
            if mediaDescription == nil { mediaDescription = text }
        case "pubdate", "published":
            if let date = RSSDateParser.parse(text) {
                currentItem?.publishedAt = date
                hasPrimaryDate = true
            }
        case "updated", "dc:date":
            // Only a fallback: an edit date must not replace the original publication date.
            if !hasPrimaryDate, let date = RSSDateParser.parse(text) {
                currentItem?.publishedAt = date
            }
        default:
            break
        }
    }
}

enum RSSParserError: LocalizedError {
    case invalidFeed

    var errorDescription: String? {
        "The feed could not be parsed."
    }
}

enum FeedError: LocalizedError {
    case invalidResponse
    case serverError(Int)
    case tooLarge
    case noFeedFound

    var errorDescription: String? {
        switch self {
        case .invalidResponse:
            return "Invalid response from server."
        case .serverError(let statusCode):
            return "The feed server returned an error (HTTP \(statusCode))."
        case .tooLarge:
            return "That feed is too large to download."
        case .noFeedFound:
            return "No RSS or Atom feed was found at that address."
        }
    }
}

nonisolated enum RSSDateParser {
    private static func formatter(_ format: String) -> DateFormatter {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = format
        return formatter
    }

    private static let rfc822Formatters = [
        "EEE, d MMM yyyy HH:mm:ss Z",
        "d MMM yyyy HH:mm:ss Z",
        "EEE, d MMM yyyy HH:mm Z",
        "d MMM yyyy HH:mm Z",
        "EEE, d MMM yy HH:mm:ss Z",
    ].map(formatter)

    private static let iso8601Formatter = ISO8601DateFormatter()

    /// Shorter forms that `ISO8601DateFormatter` refuses. A value without a zone is read as UTC.
    private static let looseISOFormatters: [DateFormatter] = [
        "yyyy-MM-dd'T'HH:mmXXXXX", "yyyy-MM-dd'T'HH:mm:ss", "yyyy-MM-dd'T'HH:mm", "yyyy-MM-dd",
    ].map { format in
        let loose = formatter(format)
        loose.timeZone = TimeZone(identifier: "UTC")
        return loose
    }

    private static let iso8601FractionalFormatter: ISO8601DateFormatter = {
        let formatter = ISO8601DateFormatter()
        formatter.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        return formatter
    }()

    /// RFC 822 zone names that `DateFormatter`'s numeric `Z` pattern does not understand.
    private static let zoneOffsets: [String: String] = [
        "UT": "+0000", "UTC": "+0000", "GMT": "+0000", "Z": "+0000",
        "EST": "-0500", "EDT": "-0400", "CST": "-0600", "CDT": "-0500",
        "MST": "-0700", "MDT": "-0600", "PST": "-0800", "PDT": "-0700",
    ]

    static func parse(_ string: String) -> Date? {
        let trimmed = string.trimmingCharacters(in: .whitespacesAndNewlines)
        if let date = iso8601Formatter.date(from: trimmed) ?? iso8601FractionalFormatter.date(from: trimmed) {
            return date
        }
        let normalized = normalizingZone(trimmed)
        for formatter in rfc822Formatters + looseISOFormatters {
            if let date = formatter.date(from: normalized) { return date }
        }
        return nil
    }

    private static func normalizingZone(_ string: String) -> String {
        guard let space = string.lastIndex(of: " ") else { return string }
        let zone = string[string.index(after: space)...].uppercased()
        guard let offset = zoneOffsets[zone] else { return string }
        return string[..<space] + " " + offset
    }
}

nonisolated extension String {
    var htmlEscaped: String {
        replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;")
            .replacingOccurrences(of: ">", with: "&gt;")
            .replacingOccurrences(of: "\"", with: "&quot;")
    }
}

nonisolated extension String {
    var strippingHTML: String {
        replacingOccurrences(
            of: "<(br|/p|/div|/li|/h[1-6]|/blockquote|/tr)[^>]*>",
            with: " ",
            options: [.regularExpression, .caseInsensitive]
        )
        .replacingOccurrences(of: "<[^>]+>", with: "", options: .regularExpression)
    }

    var collapsingWhitespace: String {
        split(whereSeparator: \.isWhitespace).joined(separator: " ")
    }

    /// Whether this text should replace `other` as an article's summary: `other` is empty, or it is the
    /// same text with words run together. Some feeds strip the markup from their description without
    /// leaving spaces ("View downloadsView release notes") and keep the separate elements in the content.
    func separatesWordsBetter(than other: String) -> Bool {
        if other.isEmpty { return true }
        guard count > other.count else { return false }
        return filter { !$0.isWhitespace } == other.filter { !$0.isWhitespace }
    }

    var htmlDecoded: String {
        guard contains("&") else { return self }

        var result = ""
        result.reserveCapacity(count)
        var index = startIndex

        while let ampersand = self[index...].firstIndex(of: "&") {
            result += self[index..<ampersand]

            guard let semicolon = self[ampersand...].firstIndex(of: ";"),
                  distance(from: ampersand, to: semicolon) <= 10,
                  let decoded = Self.decodeEntity(String(self[self.index(after: ampersand)..<semicolon])) else {
                result.append("&")
                index = self.index(after: ampersand)
                continue
            }

            result.append(decoded)
            index = self.index(after: semicolon)
        }

        result += self[index...]
        return result
    }

    static func decodeEntity(_ entity: String) -> Character? {
        switch entity {
        case "amp": return "&"
        case "lt": return "<"
        case "gt": return ">"
        case "quot": return "\""
        case "apos": return "'"
        case "nbsp": return "\u{00A0}"
        case "ndash": return "\u{2013}"
        case "mdash": return "\u{2014}"
        case "lsquo": return "\u{2018}"
        case "rsquo": return "\u{2019}"
        case "ldquo": return "\u{201C}"
        case "rdquo": return "\u{201D}"
        case "hellip": return "\u{2026}"
        case "copy": return "\u{00A9}"
        case "reg": return "\u{00AE}"
        case "trade": return "\u{2122}"
        default:
            guard entity.hasPrefix("#") else { return nil }
            let number = entity.dropFirst()
            let value = number.hasPrefix("x") || number.hasPrefix("X")
                ? UInt32(number.dropFirst(), radix: 16)
                : UInt32(number)
            guard let value, let scalar = Unicode.Scalar(value) else { return nil }
            return Character(scalar)
        }
    }
}
