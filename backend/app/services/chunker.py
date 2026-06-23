import logging
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

def generate_chunks(extracted_data: dict) -> list[dict]:
    """
    Splits the page-by-page text of a document into chunks using RecursiveCharacterTextSplitter.
    Configured with chunk_size=1000 and chunk_overlap=200.
    Stores document_id, page_number, chunk_index, and chunk_text for each chunk.
    """
    document_id = extracted_data["document_id"]
    pages = extracted_data["pages"]

    logger.info("Starting chunk generation for document %s", document_id)

    # Initialize the text splitter
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = []
    chunk_index = 0

    for page in pages:
        page_number = page["page_number"]
        page_text = page["text"]

        # Split text of the current page
        split_texts = text_splitter.split_text(page_text)

        for text in split_texts:
            text_snippet = text.strip()
            if text_snippet:
                chunks.append({
                    "document_id": document_id,
                    "page_number": page_number,
                    "chunk_index": chunk_index,
                    "chunk_text": text_snippet
                })
                chunk_index += 1

    logger.info("Chunk generation complete: created %d chunks for document %s", len(chunks), document_id)
    return chunks
