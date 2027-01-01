from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
import os
from dotenv import load_dotenv

load_dotenv()

PDF_PATH = os.getenv("PDF_PATH")

def ingest_pdf():
    loader = PyPDFLoader(str(PDF_PATH))
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)

    chunks = splitter.split_documents(docs)

    if not chunks:
        raise SystemExit(0)

    enriched = [
        Document(
            page_content=d.page_content,
            metadata={k: v for k, v in d.metadata.items() if v not in ("", None)}
        )
        for d in chunks
    ]  

    ids = [f"doc-{i}" for i in range(len(enriched))]

    embeddings = OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL"), check_embedding_ctx_length=False,)

    store = PGVector(
        connection=os.getenv("DATABASE_URL"),
        collection_name=os.getenv("PG_VECTOR_COLLECTION_NAME"),
        embeddings=embeddings,
        use_jsonb=True
    )

    store.add_documents(enriched, ids=ids)

    for i, doc in enumerate(enriched):
        print(f"Chunk {i + 1}:")
        print(doc.page_content)
        print("Metadata:", doc.metadata)
        print("-" * 40)  

if __name__ == "__main__":
    ingest_pdf()