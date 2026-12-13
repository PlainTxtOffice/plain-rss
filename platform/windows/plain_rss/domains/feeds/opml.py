"""Exchange folder-grouped subscriptions with other OPML readers."""

from __future__ import annotations

from dataclasses import dataclass, field
from xml.etree import ElementTree as ET

from defusedxml import ElementTree

from plain_rss.domains.feeds.addresses import secure_address, web_address

MAX_FOLDER_NAME = 80
# The sidebar's built-in groups; a new folder cannot take one of their names.
RESERVED_NAMES = frozenset({"unfiled", "podcasts", "youtube"})


def folder_name(name: str, previous: str = "") -> str:
    """Validate and trim a library folder name.

    - A folder that already has a reserved name, from an earlier version,
      keeps it when it is saved again as ``previous``.
    """
    name = name.strip()
    reserved = (
        name.casefold() in RESERVED_NAMES
        and name.casefold() != previous.casefold()
    )
    if not name or len(name) > MAX_FOLDER_NAME or reserved:
        msg = (
            "Choose a name of 1 to 80 characters other than Unfiled, "
            "Podcasts or YouTube."
        )
        raise ValueError(msg)
    return name


@dataclass(frozen=True)
class Outline:
    """A named subscription and its nearest enclosing folder."""

    title: str
    url: str
    folder: str = ""


@dataclass
class ImportResult:
    """Collect the unique usable subscriptions and skipped record counts."""

    feeds: list[Outline] = field(default_factory=list)
    duplicates: int = 0
    invalid: int = 0


def _is_wrapper(node: ET.Element) -> bool:
    """Tell whether an outline is a container named "feeds".

    - Pocket Casts and some other apps put every subscription in one such
      outline, which is not a folder the user made.
    """
    label = node.get("title") or node.get("text") or ""
    return "xmlUrl" not in node.attrib and label.strip().casefold() == "feeds"


def read_opml(payload: bytes, known: set[str]) -> ImportResult:
    """Read outlines iteratively so deeply nested folders remain usable."""
    root = ElementTree.fromstring(payload)
    body = root.find("body")
    if root.tag.lower() != "opml" or body is None:
        msg = "Choose an OPML document with a body."
        raise ValueError(msg)
    seen = known.copy()
    result = ImportResult()
    top = body.findall("outline")
    wrapper = top[0] if len(top) == 1 and _is_wrapper(top[0]) else None
    pending = [(node, "") for node in reversed(top)]
    while pending:
        node, folder = pending.pop()
        label = node.get("title") or node.get("text") or ""
        if node is wrapper:
            # Its feeds are imported without a folder.
            pass
        elif "xmlUrl" in node.attrib:
            # An http:// entry is stored as https://, the only kind loaded.
            address = secure_address(web_address(node.get("xmlUrl", "")))
            if not address:
                result.invalid += 1
            elif address in seen:
                result.duplicates += 1
            else:
                result.feeds.append(
                    Outline(label.strip() or address, address, folder)
                )
                seen.add(address)
        elif label.strip():
            try:
                folder = folder_name(label)
            except ValueError:
                folder = ""
        pending.extend(
            (child, folder) for child in reversed(node.findall("outline"))
        )
    return result


def write_opml(feeds: list[Outline]) -> bytes:
    """Serialize titles, addresses and folder grouping for export."""
    root = ET.Element("opml", version="2.0")
    ET.SubElement(
        ET.SubElement(root, "head"), "title"
    ).text = "PlainRSS Subscriptions"
    body = ET.SubElement(root, "body")
    folders: dict[str, ET.Element] = {}
    for feed in feeds:
        parent = body
        if feed.folder:
            if feed.folder not in folders:
                folders[feed.folder] = ET.SubElement(
                    body, "outline", text=feed.folder
                )
            parent = folders[feed.folder]
        ET.SubElement(
            parent,
            "outline",
            type="rss",
            text=feed.title,
            title=feed.title,
            xmlUrl=feed.url,
        )
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
