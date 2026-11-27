"""Content and static accessibility checks."""

from __future__ import annotations

from itertools import pairwise

from ..models import Page, SiteData
from ..registry import make
from .base import parse, text_of

SKIP_INPUT_TYPES = {"hidden", "submit", "button", "reset", "image"}


def _has_label(node, label_targets: set[str]) -> bool:
    attrs = node.attributes
    if attrs.get("aria-label") or attrs.get("aria-labelledby") or attrs.get("title"):
        return True
    element_id = attrs.get("id")
    if element_id and element_id in label_targets:
        return True
    parent = node.parent
    while parent is not None:
        if parent.tag == "label":
            return True
        parent = parent.parent
    return False


def run(page: Page, data: SiteData) -> list:
    tree = parse(page.html)
    results = []

    images = tree.css("img")
    if images:
        missing_alt = [node for node in images if "alt" not in node.attributes]
        evidence = "\n".join(
            (node.attributes.get("src") or "(inline)")[:120] for node in missing_alt[:5]
        )
        results.append(
            make(
                "img_alt",
                passed=not missing_alt,
                evidence=evidence,
                count=len(missing_alt),
                total=len(images),
            )
        )
    else:
        results.append(make("img_alt", passed=True, applicable=False))

    label_targets = {
        node.attributes.get("for")
        for node in tree.css("label[for]")
        if node.attributes.get("for")
    }
    inputs = [
        node
        for node in tree.css("input, select, textarea")
        if (node.attributes.get("type") or "text").lower() not in SKIP_INPUT_TYPES
    ]
    if inputs:
        unlabeled = [node for node in inputs if not _has_label(node, label_targets)]
        results.append(
            make(
                "form_labels",
                passed=not unlabeled,
                evidence="\n".join(
                    f'{node.tag} name={node.attributes.get("name") or "?"}'
                    for node in unlabeled[:5]
                ),
                count=len(unlabeled),
            )
        )
    else:
        results.append(make("form_labels", passed=True, applicable=False, evidence="no inputs"))

    buttons = list(tree.css("button")) + [
        node
        for node in tree.css("input")
        if (node.attributes.get("type") or "").lower() in ("submit", "button")
    ]
    if buttons:
        unlabeled_buttons = []
        for node in buttons:
            if node.tag == "input":
                label = (node.attributes.get("value") or "").strip()
            else:
                label = text_of(node)
            if not label and not (
                node.attributes.get("aria-label") or node.attributes.get("title")
            ):
                unlabeled_buttons.append(node)
        results.append(
            make(
                "button_text",
                passed=not unlabeled_buttons,
                evidence=f"{len(unlabeled_buttons)}/{len(buttons)} buttons without text",
                count=len(unlabeled_buttons),
            )
        )
    else:
        results.append(make("button_text", passed=True, applicable=False, evidence="no buttons"))

    links = tree.css("a[href]")
    if links:
        empty = []
        for node in links:
            if text_of(node):
                continue
            attrs = node.attributes
            if attrs.get("aria-label") or attrs.get("title"):
                continue
            if any(
                (img.attributes.get("alt") or "").strip() for img in node.css("img")
            ):
                continue
            if node.css_first("svg") is not None:
                continue
            empty.append(node)
        evidence = "\n".join(
            f'{node.attributes.get("href") or ""}'[:120] for node in empty[:5]
        )
        results.append(
            make("empty_links", passed=not empty, evidence=evidence, count=len(empty))
        )
    else:
        results.append(make("empty_links", passed=True, applicable=False, evidence="no links"))

    heading_nodes = tree.css("h1, h2, h3, h4, h5, h6")
    levels = [int(node.tag[1]) for node in heading_nodes]
    if len(levels) >= 2:
        sequence = " → ".join(f"H{level}" for level in levels[:12])
        broken = levels[0] != 1 or any(
            current - previous > 1 for previous, current in pairwise(levels)
        )
        results.append(
            make(
                "heading_hierarchy",
                passed=not broken,
                evidence=sequence,
                sequence=sequence,
            )
        )
    else:
        results.append(
            make("heading_hierarchy", passed=True, applicable=False, evidence="too few headings")
        )

    return results