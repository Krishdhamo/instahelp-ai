import os
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS

try:
    from langchain_huggingface import HuggingFaceEmbeddings
except ImportError:
    from langchain_community.embeddings import HuggingFaceEmbeddings

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
VECTOR_DB_PATH = os.path.join(DATA_DIR, "faiss_index")
KNOWLEDGE_FILES = ["faq.txt", "return_policy.txt"]
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


def _get_embeddings():
    """Load local HuggingFace embeddings cleanly, preferring cached files before network."""
    try:
        return HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL_NAME,
            model_kwargs={"local_files_only": True},
        )
    except Exception:
        return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)


def _index_is_valid() -> bool:
    index_file = os.path.join(VECTOR_DB_PATH, "index.faiss")
    pickle_file = os.path.join(VECTOR_DB_PATH, "index.pkl")
    if not (os.path.isfile(index_file) and os.path.isfile(pickle_file)):
        return False

    index_mtime = os.path.getmtime(index_file)
    for filename in KNOWLEDGE_FILES:
        filepath = os.path.join(DATA_DIR, filename)
        if os.path.isfile(filepath) and os.path.getmtime(filepath) > index_mtime:
            return False
    return True


def create_retriever(embeddings=None):
    """Builds and returns a FAISS retriever based on FAQ and return policy docs."""
    docs = []

    for file in KNOWLEDGE_FILES:
        filepath = os.path.join(DATA_DIR, file)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Knowledge document not found: {filepath}")
        loader = TextLoader(filepath, encoding="utf-8")
        docs.extend(loader.load())

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    splits = text_splitter.split_documents(docs)

    if embeddings is None:
        embeddings = _get_embeddings()

    vectorstore = FAISS.from_documents(documents=splits, embedding=embeddings)
    os.makedirs(VECTOR_DB_PATH, exist_ok=True)
    vectorstore.save_local(VECTOR_DB_PATH)

    return vectorstore.as_retriever(search_kwargs={"k": 3})


def get_retriever():
    """Loads the retriever from disk if valid and current, else rebuilds it."""
    embeddings = _get_embeddings()
    if _index_is_valid():
        try:
            vectorstore = FAISS.load_local(
                VECTOR_DB_PATH,
                embeddings,
                allow_dangerous_deserialization=True,
            )
            return vectorstore.as_retriever(search_kwargs={"k": 3})
        except Exception:
            pass
    return create_retriever(embeddings=embeddings)
