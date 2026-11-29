from app.services.document_ingestion import checksum, clean_text, detect_sections, validate_pdf, parse_pdf, DocumentIngestionError

def test_pdf_validation():
    validate_pdf(b"%PDF-1.7 fake", "paper.pdf", "application/pdf")
    try:
        validate_pdf(b"not-pdf", "paper.pdf", "application/pdf")
        assert False
    except DocumentIngestionError:
        assert True

def test_checksum_is_stable():
    assert checksum(b"abc") == checksum(b"abc")
    assert checksum(b"abc") != checksum(b"abd")

def test_text_cleaning_and_sections():
    text = "Abstract\nA  test\n\n\n1 Introduction\nBody"
    cleaned = clean_text(text)
    sections = detect_sections(cleaned)
    assert "A test" in cleaned
    assert any(s["type"] == "abstract" for s in sections)
    assert any(s["type"] == "introduction" for s in sections)

def test_text_cleaning_removes_nul_and_control_characters():
    cleaned = clean_text("Title" + chr(0) + chr(1) + chr(10) + "Body" + chr(0))
    assert cleaned == "Title" + chr(10) + "Body"
    assert chr(0) not in cleaned


def test_parse_pdf_extracts_real_page_text_and_metadata(tmp_path):
    import fitz

    source = fitz.open()
    page = source.new_page(width=300, height=400)
    page.insert_text((40, 60), "DiscoveryAI PDF extraction smoke test")
    page.insert_text((40, 90), "Evidence-grounded scientific research")
    source.set_metadata({"title": "DiscoveryAI fixture", "author": "Test"})
    pdf_bytes = source.tobytes()
    source.close()

    pdf_path = tmp_path / "fixture.pdf"
    pdf_path.write_bytes(pdf_bytes)

    parsed = parse_pdf(pdf_path)

    assert parsed["page_count"] == 1
    assert parsed["metadata"]["title"] == "DiscoveryAI fixture"
    assert "DiscoveryAI PDF extraction smoke test" in parsed["pages"][0]["text"]
    assert "Evidence-grounded scientific research" in parsed["text"]
    assert parsed["pages"][0]["blocks"] >= 1
