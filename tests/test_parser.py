from __future__ import annotations

from pathlib import Path

from wikictl.parser import (
    extract_candidate_entities,
    parse_text,
    resolve_wikilink,
)


def test_parse_frontmatter_and_links() -> None:
    text = (
        "---\n"
        "type: entity\n"
        "title: Acme Corp\n"
        "slug: acme-corp\n"
        "sources: [acme-q3-2026]\n"
        "tags: [customer]\n"
        "---\n"
        "\n"
        "# Acme Corp\n"
        "\n"
        "See [[entities/globex|Globex]] and [[concepts/pricing-strategy]].\n"
        "Revenue was $312M[^src:acme-q3-2026].\n"
        "<!-- CONTRADICTION: a vs b -->\n"
    )
    page = parse_text(text, Path("/tmp/x.md"), "wiki/entities/acme-corp.md")
    assert page.type == "entity"
    assert page.title == "Acme Corp"
    assert page.slug == "acme-corp"
    assert page.sources == ["acme-q3-2026"]
    assert page.tags == ["customer"]
    assert len(page.wikilinks) == 2
    assert page.wikilinks[0].target == "entities/globex"
    assert page.wikilinks[0].alias == "Globex"
    assert page.wikilinks[1].target == "concepts/pricing-strategy"
    assert page.wikilinks[1].alias is None
    assert len(page.citations) == 1
    assert page.citations[0].slug == "acme-q3-2026"
    assert len(page.contradictions) == 1


def test_no_frontmatter() -> None:
    text = "# Plain\n\nSome body text here."
    page = parse_text(text, Path("/tmp/x.md"), "x.md")
    assert page.frontmatter == {}
    assert page.title in ("Plain", "x")  # falls back to heading


def test_resolve_wikilink() -> None:
    known = {"wiki/entities/acme-corp.md", "wiki/concepts/pricing.md"}
    slugs = {"acme-corp": "wiki/entities/acme-corp.md"}
    assert resolve_wikilink("entities/acme-corp", known, slugs) == "wiki/entities/acme-corp.md"
    assert resolve_wikilink("acme-corp", known, slugs) == "wiki/entities/acme-corp.md"
    assert resolve_wikilink("nothing", known, slugs) is None


def test_wikilink_preserves_section_anchor() -> None:
    text = "See [[concepts/auth#mfa-flow]] for the MFA section."
    page = parse_text(text, Path("/tmp/x.md"), "x.md")
    assert len(page.wikilinks) == 1
    link = page.wikilinks[0]
    assert link.target == "concepts/auth"
    assert link.fragment == "#mfa-flow"
    assert link.raw_target == "concepts/auth#mfa-flow"


def test_wikilink_preserves_block_reference() -> None:
    text = "See [[concepts/auth^block-abc123]] block ref."
    page = parse_text(text, Path("/tmp/x.md"), "x.md")
    assert len(page.wikilinks) == 1
    link = page.wikilinks[0]
    assert link.target == "concepts/auth"
    assert link.fragment == "^block-abc123"
    assert link.raw_target == "concepts/auth^block-abc123"


def test_wikilink_no_fragment() -> None:
    text = "See [[concepts/auth]] plain."
    page = parse_text(text, Path("/tmp/x.md"), "x.md")
    assert page.wikilinks[0].target == "concepts/auth"
    assert page.wikilinks[0].fragment is None
    assert page.wikilinks[0].raw_target == "concepts/auth"


def test_resolve_wikilink_handles_fragments() -> None:
    known = {"wiki/concepts/auth.md"}
    slugs: dict[str, str] = {}
    assert (
        resolve_wikilink("concepts/auth#mfa", known, slugs)
        == "wiki/concepts/auth.md"
    )
    assert (
        resolve_wikilink("concepts/auth^block-id", known, slugs)
        == "wiki/concepts/auth.md"
    )


def test_extract_candidate_entities() -> None:
    text = (
        "Acme Corp announced a partnership with Globex Corp. "
        "Acme Corp is based in Chicago. "
        "Acme also expanded into EU markets."
    )
    ents = extract_candidate_entities(text)
    assert any("Acme Corp" in e for e in ents)
    assert any("Globex Corp" in e for e in ents)
