import SwiftUI
import WebKit
import ImageIO

/// Only these URL schemes can ever leave the reader, and only after an explicit tap/permission.
nonisolated enum ReaderURL {
    static func allowed(_ value: String, relativeTo base: URL? = nil) -> URL? {
        guard !value.unicodeScalars.contains(where: { $0.value < 32 || $0.value == 127 }),
              let url = URL(string: value.trimmingCharacters(in: .whitespacesAndNewlines), relativeTo: base)?.absoluteURL,
              ["http", "https"].contains(url.scheme?.lowercased() ?? ""),
              url.host?.isEmpty == false, url.user == nil, url.password == nil else { return nil }
        return url
    }

    /// Whether the app itself may load this address. Plain http is refused, whatever iOS would allow for
    /// the host. Debug builds also accept http to this device, where the tests' local server runs.
    static func isSecure(_ url: URL) -> Bool {
        let scheme = url.scheme?.lowercased()
        if scheme == "https" { return true }
        #if DEBUG
        if scheme == "http", let host = url.host?.lowercased(), ["127.0.0.1", "localhost", "::1"].contains(host) {
            return true
        }
        #endif
        return false
    }

    /// The address the app loads in place of this one: an http address becomes its https form.
    static func secured(_ url: URL) -> URL {
        guard !isSecure(url), url.scheme?.lowercased() == "http",
              var components = URLComponents(url: url, resolvingAgainstBaseURL: true) else { return url }
        components.scheme = "https"
        if components.port == 80 { components.port = nil }
        return components.url ?? url
    }
}

nonisolated struct ReaderInput: Equatable {
    var title: String
    var metadata: String
    var body: String
    var baseURL: URL?
    var allowsImages: Bool
}

nonisolated struct ReaderDocument {
    var html: String
    var images: [URL: URL]
    var links: [URL: URL]
}

/// Reconstructs a small HTML vocabulary. No publisher CSS, attributes, executable markup,
/// namespaces, raw text elements, URLs or document controls enter the generated document.
nonisolated enum ReaderSanitizer {
    static let formatting: Set<String> = [
        "p", "div", "span", "br", "hr", "strong", "b", "em", "i", "u", "s", "h1", "h2", "h3", "h4", "h5", "h6",
        "ul", "ol", "li", "blockquote", "pre", "code", "table", "thead", "tbody", "tfoot", "tr", "td", "th",
        "figure", "figcaption", "a",
    ]
    static let discarded: Set<String> = ["script", "style", "iframe", "object", "embed", "svg", "math", "form", "video", "audio", "template", "noscript", "textarea", "title", "xmp", "plaintext"]
    static let rawText: Set<String> = ["script", "style", "template", "noscript", "textarea", "title", "xmp", "plaintext"]
    static func escaped(_ text: String) -> String {
        text.replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;").replacingOccurrences(of: ">", with: "&gt;").replacingOccurrences(of: "\"", with: "&quot;")
    }
    // Deliberately small named-entity vocabulary; unknown entities remain harmless literal text.
    static func decoded(_ text: String) -> String {
        let chars = Array(text); var result = ""; var index = 0
        let named = ["amp": "&", "lt": "<", "gt": ">", "quot": "\"", "apos": "'", "nbsp": " ", "colon": ":", "Tab": "\t", "NewLine": "\n"]
        while index < chars.count {
            if chars[index] == "&", let end = chars[(index + 1)...].prefix(16).firstIndex(of: ";") {
                let name = String(chars[(index + 1)..<end]); var replacement = named[name] ?? String.decodeEntity(name).map(String.init)
                if name.hasPrefix("#") {
                    let hex = name.lowercased().hasPrefix("#x")
                    if let code = UInt32(name.dropFirst(hex ? 2 : 1), radix: hex ? 16 : 10), let scalar = UnicodeScalar(code) { replacement = String(scalar) }
                }
                if let replacement { result += replacement; index = end + 1; continue }
            }
            result.append(chars[index]); index += 1
        }
        return result
    }
    static func document(_ input: ReaderInput, generation: String = UUID().uuidString.lowercased()) -> ReaderDocument {
        var scanner = MarkupScanner(input.body.prefix(500_000))
        var body = BodyBuilder(input: input, generation: generation)
        while !scanner.isAtEnd {
            guard scanner.atTagOpening else {
                body.addText(scanner.readText())
                continue
            }
            if scanner.skipComment() { continue }
            // A '<' that does not start a tag, comment, or declaration ("a < b", "<3") is text.
            guard scanner.startsTag else {
                body.addLessThan()
                scanner.skipCharacter()
                continue
            }
            // A tag cut off by the end of the input ends the article there.
            guard let tag = scanner.readTag() else { break }
            body.add(tag)
        }
        let output = body.output, images = body.images, links = body.links
        let nonce = UUID().uuidString
        let imagePolicy = input.allowsImages ? "rss-image:" : "'none'"
        let policy = [
            "default-src 'none'", "script-src 'none'", "style-src 'nonce-\(nonce)'", "img-src \(imagePolicy)",
            "connect-src 'none'", "frame-src 'none'", "object-src 'none'", "media-src 'none'",
            "font-src 'none'", "base-uri 'none'", "form-action 'none'",
        ].map { $0 + ";" }.joined(separator: " ")
        // Each line ending in a backslash runs on into the next, so the page is one line as before.
        let html = """
        <!doctype html><html><head><meta charset="utf-8">\
        <meta name="viewport" content="width=device-width,initial-scale=1">\
        <meta http-equiv="Content-Security-Policy" content="\(policy)">\
        <meta http-equiv="x-dns-prefetch-control" content="off"><style nonce="\(nonce)">
        :root{color-scheme:light dark}\
        body{font:-apple-system-body;line-height:1.55;margin:8px 20px 48px;overflow-wrap:break-word}\
        h1{font:-apple-system-title1;font-weight:bold}.meta{color:#8e8e93;margin-bottom:24px}\
        img{max-width:100%;height:auto}a{color:#e0521a}blockquote{border-left:3px solid #888;padding-left:14px}\
        pre,table{overflow-x:auto}code{font-family:ui-monospace,Menlo,monospace}
        </style></head><body><h1>\(escaped(input.title))</h1><p class="meta">\(escaped(input.metadata))</p>\(output)</body></html>
        """
        return ReaderDocument(html: html, images: images, links: links)
    }
}

/// One tag read from an article's markup. Attribute values are already decoded.
nonisolated struct ReaderTag {
    var name: String
    var closing: Bool
    var selfClosing: Bool
    var attributes: [String: String]
}

extension ReaderSanitizer {
    /// Walks an article's markup one character at a time, reading text runs, comments and tags.
    nonisolated struct MarkupScanner {
        private let chars: [Character]
        private var pos = 0

        init(_ markup: Substring) { chars = Array(markup) }

        var isAtEnd: Bool { pos >= chars.count }
        var atTagOpening: Bool { chars[pos] == "<" }

        /// Whether the '<' here starts a tag, closing tag, comment or declaration.
        var startsTag: Bool {
            let lead = pos + 1 < chars.count && chars[pos + 1] == "/" ? pos + 2 : pos + 1
            guard lead < chars.count, chars[lead].isASCII else { return false }
            return chars[lead].isLetter || chars[lead] == "!" || chars[lead] == "?"
        }

        mutating func skipCharacter() { pos += 1 }

        /// The text up to the next '<' or the end.
        mutating func readText() -> String {
            let start = pos
            while pos < chars.count && chars[pos] != "<" { pos += 1 }
            return String(chars[start..<pos])
        }

        /// Skips a comment, up to and including "-->" or to the end. Returns false when none starts here.
        mutating func skipComment() -> Bool {
            guard String(chars[pos..<min(pos + 4, chars.count)]) == "<!--" else { return false }
            pos += 4
            while pos + 2 < chars.count && String(chars[pos...pos + 2]) != "-->" { pos += 1 }
            pos = min(chars.count, pos + 3)
            return true
        }

        /// Reads the tag that starts here. Returns nil when the input ends before its '>'.
        mutating func readTag() -> ReaderTag? {
            pos += 1
            var closing = false
            if pos < chars.count && chars[pos] == "/" { closing = true; pos += 1 }
            let nameStart = pos
            while pos < chars.count && chars[pos].isASCII && (chars[pos].isLetter || chars[pos].isNumber) { pos += 1 }
            let name = String(chars[nameStart..<pos]).lowercased()
            var attributes: [String: String] = [:]
            while pos < chars.count {
                skipWhitespace()
                if pos >= chars.count { break }
                if chars[pos] == ">" {
                    let selfClosing = chars[pos - 1] == "/"
                    pos += 1
                    return ReaderTag(name: name, closing: closing, selfClosing: selfClosing, attributes: attributes)
                }
                if chars[pos] == "/" { pos += 1; continue }
                guard let attribute = readAttribute() else { pos += 1; continue }
                // The first of repeated attributes wins.
                if attributes[attribute.key] == nil { attributes[attribute.key] = ReaderSanitizer.decoded(attribute.value) }
            }
            return nil
        }

        private mutating func skipWhitespace() {
            while pos < chars.count && chars[pos].isWhitespace { pos += 1 }
        }

        /// Reads `key`, `key=value` or `key="value"`. Returns nil, moving nowhere, when no name starts here.
        private mutating func readAttribute() -> (key: String, value: String)? {
            let start = pos
            while pos < chars.count && !chars[pos].isWhitespace && !["=", ">", "/"].contains(chars[pos]) { pos += 1 }
            guard pos > start else { return nil }
            let key = String(chars[start..<pos]).lowercased()
            skipWhitespace()
            guard pos < chars.count && chars[pos] == "=" else { return (key, "") }
            pos += 1
            skipWhitespace()
            return (key, readValue())
        }

        private mutating func readValue() -> String {
            if pos < chars.count && ["'", "\""].contains(chars[pos]) {
                let quote = chars[pos]
                pos += 1
                let start = pos
                while pos < chars.count && chars[pos] != quote { pos += 1 }
                let value = String(chars[start..<pos])
                if pos < chars.count { pos += 1 }
                return value
            }
            let start = pos
            while pos < chars.count && !chars[pos].isWhitespace && chars[pos] != ">" { pos += 1 }
            return String(chars[start..<pos])
        }
    }

    /// Writes the reader's own markup for each piece the scanner reads, keeping only the allowed vocabulary.
    nonisolated struct BodyBuilder {
        let input: ReaderInput
        let generation: String
        private(set) var output = ""
        private(set) var images: [URL: URL] = [:]
        private(set) var links: [URL: URL] = [:]
        /// The discarded elements still open, innermost last. Nothing inside them is written.
        private var suppressed: [String] = []

        init(input: ReaderInput, generation: String) {
            self.input = input
            self.generation = generation
        }

        mutating func addText(_ text: String) {
            if suppressed.isEmpty { output += ReaderSanitizer.escaped(ReaderSanitizer.decoded(text)) }
        }

        mutating func addLessThan() {
            if suppressed.isEmpty { output += "&lt;" }
        }

        mutating func add(_ tag: ReaderTag) {
            if !suppressed.isEmpty { trackSuppressed(tag); return }
            if ReaderSanitizer.discarded.contains(tag.name) { startDiscarded(tag); return }
            if tag.name == "img", !tag.closing { addImage(tag.attributes); return }
            guard ReaderSanitizer.formatting.contains(tag.name) else { return }
            if tag.closing { output += "</\(tag.name)>"; return }
            addOpening(tag)
        }

        /// Inside a discarded element only tags of the same name count, so nested ones close in order.
        private mutating func trackSuppressed(_ tag: ReaderTag) {
            guard tag.name == suppressed.last else { return }
            if tag.closing { suppressed.removeLast() } else { suppressed.append(tag.name) }
        }

        private mutating func startDiscarded(_ tag: ReaderTag) {
            // "<iframe … />" has no closing tag to wait for. Elements whose content is raw text keep
            // waiting, so a script's source never shows as article text.
            let endsItself = tag.name == "embed" || (tag.selfClosing && !ReaderSanitizer.rawText.contains(tag.name))
            if !tag.closing && !endsItself { suppressed.append(tag.name) }
        }

        private mutating func addImage(_ attributes: [String: String]) {
            let alt = ReaderSanitizer.escaped(attributes["alt"] ?? "Image")
            if input.allowsImages, images.count < 40,
               let value = attributes["src"],
               let remote = ReaderURL.allowed(value, relativeTo: input.baseURL).map(ReaderURL.secured),
               let local = URL(string: "rss-image://\(generation)/\(images.count)") {
                images[local] = remote
                output += "<img src=\"\(local.absoluteString)\" alt=\"\(alt)\">"
            } else {
                output += "<span> [\(alt)] </span>"
            }
        }

        private mutating func addOpening(_ tag: ReaderTag) {
            if tag.name == "a", let value = tag.attributes["href"],
               let remote = ReaderURL.allowed(value, relativeTo: input.baseURL),
               let local = URL(string: "rss-link://\(generation)/\(links.count)") {
                links[local] = remote
                output += "<a href=\"\(local.absoluteString)\">"
            } else {
                output += "<\(tag.name)>"
            }
        }
    }
}

nonisolated final class ReaderRedirectDelegate: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    private var redirects = 0
    func urlSession(
        _ session: URLSession,
        task: URLSessionTask,
        willPerformHTTPRedirection response: HTTPURLResponse,
        newRequest request: URLRequest,
        completionHandler: @escaping @Sendable (URLRequest?) -> Void
    ) {
        redirects += 1
        guard redirects <= 3, let url = request.url, ReaderURL.allowed(url.absoluteString) != nil, ReaderURL.isSecure(url) else { completionHandler(nil); return }
        var clean = URLRequest(url: url); clean.cachePolicy = .reloadIgnoringLocalCacheData
        completionHandler(clean)
    }
}

nonisolated enum ReaderImageFetcher {
    /// Downloads, checks and re-encodes one image, off the main actor.
    @concurrent static func fetch(_ url: URL) async throws -> Data {
        guard ReaderURL.allowed(url.absoluteString) != nil, ReaderURL.isSecure(url) else { throw URLError(.unsupportedURL) }
        let config = URLSessionConfiguration.ephemeral
        config.urlCache = nil; config.httpCookieStorage = nil; config.urlCredentialStorage = nil
        config.httpShouldSetCookies = false; config.timeoutIntervalForRequest = 15; config.timeoutIntervalForResource = 20
        let session = URLSession(configuration: config)
        defer { session.invalidateAndCancel() }
        var request = URLRequest(url: url); request.cachePolicy = .reloadIgnoringLocalCacheData
        let (bytes, response) = try await session.bytes(for: request, delegate: ReaderRedirectDelegate())
        guard let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode),
              ["image/png", "image/jpeg", "image/gif", "image/webp"].contains(http.mimeType?.lowercased() ?? ""),
              http.expectedContentLength <= 5_000_000 else { throw URLError(.cannotDecodeContentData) }
        var data = Data()
        for try await byte in bytes {
            try Task.checkCancellation()
            guard data.count < 5_000_000 else { throw URLError(.dataLengthExceedsMaximum) }
            data.append(byte)
        }
        guard let source = CGImageSourceCreateWithData(data as CFData, nil),
              let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
              let width = properties[kCGImagePropertyPixelWidth] as? Int,
              let height = properties[kCGImagePropertyPixelHeight] as? Int,
              width > 0, height > 0, width <= 8000, height <= 8000, width * height <= 16_000_000,
              let image = CGImageSourceCreateThumbnailAtIndex(source, 0, [
                  kCGImageSourceCreateThumbnailFromImageAlways: true,
                  kCGImageSourceThumbnailMaxPixelSize: 1024,
                  kCGImageSourceCreateThumbnailWithTransform: true
              ] as CFDictionary) else { throw URLError(.cannotDecodeContentData) }
        let output = NSMutableData()
        guard let destination = CGImageDestinationCreateWithData(output, "public.png" as CFString, 1, nil) else { throw URLError(.cannotDecodeContentData) }
        CGImageDestinationAddImage(destination, image, nil)
        guard CGImageDestinationFinalize(destination) else { throw URLError(.cannotDecodeContentData) }
        return output as Data
    }
}

@MainActor final class ReaderImageHandler: NSObject, WKURLSchemeHandler {
    private var urls: [URL: URL] = [:]
    private var tasks: [ObjectIdentifier: Task<Void, Never>] = [:]
    func replace(_ urls: [URL: URL]) {
        for task in tasks.values { task.cancel() }; tasks.removeAll(); self.urls = urls
    }
    func webView(_ webView: WKWebView, start urlSchemeTask: any WKURLSchemeTask) {
        let id = ObjectIdentifier(urlSchemeTask)
        guard let local = urlSchemeTask.request.url, let remote = urls[local] else {
            urlSchemeTask.didFailWithError(URLError(.unsupportedURL)); return
        }
        tasks[id] = Task { [weak self] in
            do {
                let data = try await ReaderImageFetcher.fetch(remote)
                guard let self, self.tasks[id] != nil, !Task.isCancelled else { return }
                self.tasks.removeValue(forKey: id)
                urlSchemeTask.didReceive(URLResponse(url: local, mimeType: "image/png", expectedContentLength: data.count, textEncodingName: nil))
                urlSchemeTask.didReceive(data); urlSchemeTask.didFinish()
            } catch {
                guard let self, self.tasks[id] != nil, !Task.isCancelled else { return }
                self.tasks.removeValue(forKey: id); urlSchemeTask.didFailWithError(error)
            }
        }
    }
    func webView(_ webView: WKWebView, stop urlSchemeTask: any WKURLSchemeTask) {
        tasks.removeValue(forKey: ObjectIdentifier(urlSchemeTask))?.cancel()
    }
}

@MainActor final class PrivateReaderSession: NSObject, WKNavigationDelegate {
    let webView: WKWebView
    private let images = ReaderImageHandler()
    private var pending: ReaderInput?
    private var rulesReady = false
    private var expectedLocalNavigation = false
    private var compilation: Task<Void, Never>?
    private(set) var document: ReaderDocument?
    var didFinish: (() -> Void)?
    let openExternal: @MainActor (URL) -> Void
    init(openExternal: @escaping @MainActor (URL) -> Void = { UIApplication.shared.open($0, options: [:], completionHandler: nil) }) {
        self.openExternal = openExternal
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.defaultWebpagePreferences.allowsContentJavaScript = false
        config.setURLSchemeHandler(images, forURLScheme: "rss-image")
        webView = WKWebView(frame: .zero, configuration: config)
        super.init()
        webView.navigationDelegate = self; webView.isOpaque = false
        webView.backgroundColor = .clear; webView.scrollView.backgroundColor = .clear
        compilation = Task { [weak self] in
            do {
                let blockRemote = #"[{"trigger":{"url-filter":"^https?://"},"action":{"type":"block"}}]"#
                let rules = try await WKContentRuleListStore.default().compileContentRuleList(
                    forIdentifier: "RSSPrivateReader-v1", encodedContentRuleList: blockRemote)
                guard let self, !Task.isCancelled, let rules else { return }
                self.webView.configuration.userContentController.add(rules)
                self.rulesReady = true; self.render()
            } catch {
                guard let self, !Task.isCancelled else { return }
                self.expectedLocalNavigation = true
                self.webView.loadHTMLString("<p>Unable to open the private reader. Open the full article in your browser.</p>", baseURL: nil)
            }
        }
    }
    func load(_ input: ReaderInput) {
        guard pending != input else { return }
        pending = input; images.replace([:]); webView.stopLoading()
        if rulesReady { render() }
    }
    private func render() {
        guard let pending else { return }
        let doc = ReaderSanitizer.document(pending); document = doc
        images.replace(doc.images); expectedLocalNavigation = true
        webView.loadHTMLString(doc.html, baseURL: nil)
    }
    func cancel() {
        compilation?.cancel(); pending = nil; document = nil
        images.replace([:]); webView.stopLoading(); expectedLocalNavigation = false
    }
    func destination(for url: URL, explicitlyTapped: Bool) -> URL? {
        guard explicitlyTapped, let remote = document?.links[url] else { return nil }
        return ReaderURL.allowed(remote.absoluteString)
    }
    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction) async -> WKNavigationActionPolicy {
        guard let url = navigationAction.request.url else { return .cancel }
        if expectedLocalNavigation, navigationAction.navigationType == .other,
           navigationAction.targetFrame?.isMainFrame == true, url.absoluteString == "about:blank" {
            expectedLocalNavigation = false; return .allow
        }
        if let remote = destination(for: url, explicitlyTapped: navigationAction.navigationType == .linkActivated) { openExternal(remote) }
        return .cancel
    }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) { didFinish?() }
}

struct PrivateArticleWebView: UIViewRepresentable {
    var input: ReaderInput
    func makeCoordinator() -> PrivateReaderSession { PrivateReaderSession() }
    func makeUIView(context: Context) -> WKWebView { context.coordinator.webView }
    func updateUIView(_ uiView: WKWebView, context: Context) { context.coordinator.load(input) }
    static func dismantleUIView(_ uiView: WKWebView, coordinator: PrivateReaderSession) { coordinator.cancel() }
}
