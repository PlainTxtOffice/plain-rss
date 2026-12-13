import Foundation

/// The group a feed is listed under in the feed list.
nonisolated enum FeedSection: Hashable {
    /// Feeds in no folder that are neither podcasts nor YouTube feeds.
    case unfiled
    /// Podcasts in no folder.
    case podcasts
    /// YouTube channels and playlists in no folder.
    case youTube
    /// A folder the user created.
    case folder(String)

    /// The key that remembers whether the group is collapsed.
    var collapseID: String {
        switch self {
        case .unfiled: return CollapsedFolders.unfiled
        case .podcasts: return CollapsedFolders.podcasts
        case .youTube: return CollapsedFolders.youTube
        case .folder(let id): return id
        }
    }

    /// The name of a built-in group, or nil for a folder.
    var builtInName: String? {
        switch self {
        case .unfiled: return "Unfiled"
        case .podcasts: return "Podcasts"
        case .youTube: return "YouTube"
        case .folder: return nil
        }
    }

    var systemImage: String {
        switch self {
        case .unfiled: return "tray"
        case .podcasts: return "mic"
        case .youTube: return "play.rectangle"
        case .folder: return "folder"
        }
    }
}

/// Sorts feeds into the feed list's groups. A feed the user put in a folder stays there. A feed
/// in no folder goes to Podcasts or YouTube when it is one, and to Unfiled otherwise.
nonisolated enum FeedSections {
    typealias Folder = (id: String, name: String)

    /// Names a new folder cannot take, because a built-in group has them.
    static let reservedNames = ["Unfiled", "Podcasts", "YouTube"]

    /// The built-in group for a feed in no folder.
    static func builtIn(url: String, isPodcast: Bool?) -> FeedSection {
        if YouTubeAddress.isFeed(url) { return .youTube }
        return isPodcast == true ? .podcasts : .unfiled
    }

    /// The group a feed is listed under. A folder the user named Podcasts or YouTube before the
    /// app had those groups takes the group's place, so the name never appears twice.
    static func section(url: String, isPodcast: Bool?, folderID: String?, folders: [Folder]) -> FeedSection {
        if let folderID, folders.contains(where: { $0.id == folderID }) { return .folder(folderID) }
        let section = builtIn(url: url, isPodcast: isPodcast)
        guard section != .unfiled, let name = section.builtInName,
              let namesake = folders.first(where: { $0.name.caseInsensitiveCompare(name) == .orderedSame })
        else { return section }
        return .folder(namesake.id)
    }

    /// The name OPML export gives a feed's group, or nil for a feed that is unfiled.
    static func exportName(url: String, isPodcast: Bool?, folderID: String?, folders: [Folder]) -> String? {
        switch section(url: url, isPodcast: isPodcast, folderID: folderID, folders: folders) {
        case .unfiled: return nil
        case .folder(let id): return folders.first { $0.id == id }?.name
        case .podcasts, .youTube: return builtIn(url: url, isPodcast: isPodcast).builtInName
        }
    }
}

@MainActor
extension FeedSections {
    private static func plain(_ folders: [FeedFolder]) -> [Folder] { folders.map { ($0.id, $0.name) } }

    static func section(of feed: Feed, folders: [FeedFolder]) -> FeedSection {
        section(url: feed.url, isPodcast: feed.isPodcast, folderID: feed.folderID, folders: plain(folders))
    }

    static func exportName(of feed: Feed, folders: [FeedFolder]) -> String? {
        exportName(url: feed.url, isPodcast: feed.isPodcast, folderID: feed.folderID, folders: plain(folders))
    }

    /// The Move to folder entry that takes a feed out of every folder, named for the group it would join.
    /// Nil when one of the user's folders stands in for that group, since the folder is already in the list.
    static func noFolderName(for feed: Feed, folders: [FeedFolder]) -> String? {
        section(url: feed.url, isPodcast: feed.isPodcast, folderID: nil, folders: plain(folders)).builtInName
    }
}

@MainActor
extension FeedSection {
    /// The filter that shows the group's articles.
    var filter: FeedFilter {
        switch self {
        case .unfiled: return .unfiled
        case .podcasts: return .podcasts
        case .youTube: return .youTube
        case .folder(let id): return .folder(id)
        }
    }
}

@MainActor
extension FeedFilter {
    /// The feed-list group this filter shows, or nil for a filter that is not a group.
    var section: FeedSection? {
        switch self {
        case .unfiled: return .unfiled
        case .podcasts: return .podcasts
        case .youTube: return .youTube
        case .folder(let id): return .folder(id)
        case .all, .unread, .starred, .feed: return nil
        }
    }
}
