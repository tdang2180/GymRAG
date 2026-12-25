from pathlib import Path

import pytest

from rag.ingest.build import build_chunks
from rag.ingest.chunk import chunk_sections
from rag.ingest.fetch import fetch_html
from rag.ingest.parse import parse_sections
from rag.ingest.sources import Source

FIXTURES = Path(__file__).parent / "fixtures"
SOURCE = Source("faq", "FAQ", "https://example.com/faq")


def fixture(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def chunks_for(html, max_words=350):
    return chunk_sections(SOURCE, parse_sections(html, "Page"), max_words)


def test_hidden_modal_answers_are_kept_under_their_question():
    chunks = chunks_for(fixture("sample_faq.html"))
    paused = [c for c in chunks if "Pause My Membership" in c.heading]
    assert any("$8 per month" in c.chunk_text for c in paused)
    assert any("$30 pause fee" in c.chunk_text for c in chunks)


def test_cancel_answer_is_in_a_cancel_section():
    chunks = chunks_for(fixture("sample_faq.html"))
    cancel = [c for c in chunks if c.heading.endswith("Cancel My Membership")]
    assert any("renew every month" in c.chunk_text for c in cancel)


def test_page_chrome_and_widgets_do_not_leak():
    text = " ".join(c.chunk_text for c in chunks_for(fixture("sample_faq.html")))
    assert "Close" not in text
    assert "Loading" not in text
    assert "function" not in text
    assert "Welcome" not in text
    assert "Copyright" not in text


def test_terms_split_into_one_section_per_h2():
    headings = {c.heading for c in chunks_for(fixture("sample_terms.html"))}
    assert "Terms & Conditions > Arbitration" in headings
    assert "Terms & Conditions > Disclaimers" in headings


def test_long_sections_split_between_paragraphs_and_repeat_the_heading():
    paragraphs = "".join(f"<p>{f'word{n} ' * 100}</p>" for n in range(4))
    chunks = chunks_for(f"<main><h1>Long</h1>{paragraphs}</main>", max_words=250)
    assert len(chunks) == 2
    assert {c.heading for c in chunks} == {"Long"}
    assert all(len(c.chunk_text.split()) <= 250 for c in chunks)


def test_repeated_headings_get_distinct_chunk_ids():
    html = "<main><h2>Fees</h2><p>The first fee is ten dollars.</p><h2>Fees</h2><p>The second fee is five dollars.</p></main>"
    chunks = chunks_for(html)
    assert len({c.chunk_id for c in chunks}) == 2


def test_chunk_ids_are_stable_when_the_text_changes():
    html = "<main><h2>Fees</h2><p>The fee is ten dollars.</p></main>"
    first, second = chunks_for(html)[0], chunks_for(html)[0]
    assert first == second
    changed = chunks_for(html.replace("ten", "five"))[0]
    assert changed.chunk_id == first.chunk_id


def test_table_rows_become_header_value_lines():
    html = """<main><h2>Plans</h2><table>
        <tr><th>Plan</th><th>Price</th></tr>
        <tr><td>Basic</td><td>$10</td></tr>
        <tr><td>Premier</td><td>$25</td></tr></table></main>"""
    text = chunks_for(html)[0].chunk_text
    assert text.splitlines() == ["Plan: Basic; Price: $10", "Plan: Premier; Price: $25"]


def test_layout_tables_are_filtered_like_other_text():
    html = """<main><h2>Pass</h2>
        <table><tr><td>Please wait ...</td></tr></table>
        <table><tr><td>Guests must show a photo ID at the front desk.</td></tr></table></main>"""
    assert chunks_for(html)[0].chunk_text == "Guests must show a photo ID at the front desk."


def test_label_tables_become_label_value_lines_and_keep_notes():
    html = """<main><h2>Pricing</h2><table>
        <tr><td>First Month Dues</td><td>$24.99</td></tr>
        <tr><td>Initial Term (month):</td><td>N/A</td></tr>
        <tr><td colspan="2">Annual fees are billed in 14 days and every year after.</td></tr></table></main>"""
    assert chunks_for(html)[0].chunk_text.splitlines() == [
        "First Month Dues: $24.99",
        "Initial Term (month): N/A",
        "Annual fees are billed in 14 days and every year after.",
    ]


def test_javascript_links_and_shortened_blurbs_are_dropped():
    full = "Geared for the cycle enthusiast who wants to take it to the next level."
    html = f"""<main><h1>Classes</h1><div>
        <strong>Cycle Zone</strong>
        <div>{full[:40]}...
        <div><a href="javascript:void(0);">More Information</a>
        <span class="hidden"><span>Cycle Zone</span><br/><span>{full}</span></span></div></div></div></main>"""
    assert chunks_for(html)[0].chunk_text == f"Cycle Zone {full}"


def test_blurb_contained_in_a_longer_paragraph_is_dropped():
    blurb = "Join a friendly class that mixes cardio and strength work for everyone."
    html = f"<main><h1>Classes</h1><p>{blurb}</p><p>Cardio Mix {blurb}</p></main>"
    assert chunks_for(html)[0].chunk_text == f"Cardio Mix {blurb}"


def test_heading_prefix_labels_every_chunk_of_the_source():
    source = Source("price", "Pricing", "https://example.com/p", heading_prefix="Example pricing for one club")
    sections = parse_sections("<main><h1>Plans</h1><p>The basic plan has low monthly dues.</p></main>", "x")
    chunk = chunk_sections(source, sections)[0]
    assert chunk.heading == "Example pricing for one club > Plans"


def test_text_before_any_heading_uses_the_page_title():
    sections = parse_sections("<main><p>Hello there, members of the club.</p></main>", "Page title")
    assert sections[0].heading == "Page title"


def test_only_prose_is_kept_not_labels_menus_or_buttons():
    html = """<main><h1>Guest pass</h1>
        <ul><li><a href="#">Suspend My Membership</a></li><li><a href="#">YouTube</a></li></ul>
        <p>Select a Club</p><p>ZIP CODE / POSTAL CODE</p><p>Please wait ...</p>
        <p>Enter your Zip Code or Postal Code, then Find Club</p>
        <p>Redeemable by non-members only.</p>
        <p>If you must send in a payment, address it to PO Box 100, Springfield XX 00000</p></main>"""
    text = chunks_for(html)[0].chunk_text.splitlines()
    assert text == [
        "Redeemable by non-members only.",
        "If you must send in a payment, address it to PO Box 100, Springfield XX 00000",
    ]


def test_site_header_footer_nav_and_locations_are_ignored():
    html = """<body><header><p>Welcome to Sample Gym, find a club near you today.</p></header>
        <nav><p>Locations and classes and personal training for everyone.</p></nav>
        <div role="main"><h1>Rules</h1><p>Members must bring a photo ID to the front desk.</p></div>
        <footer><p>Copyright Sample Gym, all rights reserved worldwide.</p></footer></body>"""
    chunks = chunks_for(html)
    assert [c.chunk_text for c in chunks] == ["Members must bring a photo ID to the front desk."]


def test_page_without_a_main_region_is_rejected():
    with pytest.raises(ValueError):
        parse_sections("<body><p>Just some text on the page here.</p></body>", "Page")


def test_build_chunks_fetches_every_source_with_a_delay(monkeypatch):
    sleeps = []
    monkeypatch.setattr("rag.ingest.build.time.sleep", sleeps.append)
    sources = [Source("a", "A", "https://example.com/a"), Source("b", "B", "https://example.com/b")]
    pages = {
        "https://example.com/a": "<main><h1>A</h1><p>The first page has policy text.</p></main>",
        "https://example.com/b": "<main><h1>B</h1><p>The second page has policy text.</p></main>",
    }
    chunks = build_chunks(sources, fetch=pages.__getitem__, delay=3)
    assert [c.source_id for c in chunks] == ["a", "b"]
    assert sleeps == [3]


class FakeResponse:
    def __init__(self, url, text="<main></main>", status=200):
        self.url = url
        self.text = text
        self.status = status

    def raise_for_status(self):
        if self.status >= 400:
            raise RuntimeError(self.status)


def test_fetch_rejects_redirects_to_another_page(monkeypatch):
    target = "https://example.com/Pages/Gone.aspx"
    redirected = FakeResponse("https://example.com/Pages/CustomError404.aspx")
    monkeypatch.setattr("rag.ingest.fetch.requests.get", lambda *a, **k: redirected)
    with pytest.raises(ValueError):
        fetch_html(target)


def test_fetch_returns_the_page_html(monkeypatch):
    url = "https://example.com/Pages/Page.aspx"
    monkeypatch.setattr(
        "rag.ingest.fetch.requests.get",
        lambda *a, **k: FakeResponse(url, text="<main>ok</main>"),
    )
    assert fetch_html(url) == "<main>ok</main>"
