import chromadb
from chromadb.config import Settings
from typing import Dict, List
import hashlib

client = chromadb.Client(Settings(anonymized_telemetry=False))


def create_collection(project_id: str):
    try:
        client.delete_collection(project_id)
    except:
        pass
    return client.create_collection(
        name=project_id,
        metadata={"hnsw:space": "cosine"}
    )


def index_codebase(project_id: str, files: Dict) -> int:
    """Indicizza tutti i file nel vector store"""
    collection = create_collection(project_id)

    documents = []
    metadatas = []
    ids = []

    def process_node(node: Dict, name: str = "root", path: str = ""):
        current_path = f"{path}/{name}" if path else name

        if node.get('type') == 'file' and node.get('content'):
            # Chunk il file se è grande
            content = node['content']
            chunks = chunk_content(content, current_path)

            for i, chunk in enumerate(chunks):
                doc_id = hashlib.md5(f"{current_path}_{i}".encode()).hexdigest()
                documents.append(chunk['text'])
                metadatas.append({
                    "path": current_path,
                    "chunk_index": i,
                    "language": detect_language(current_path)
                })
                ids.append(doc_id)

        elif node.get('type') == 'folder':
            children = node.get('children', {})
            for child_name, child_node in children.items():
                process_node(child_node, child_name, current_path)

        else:
            # Root level - itera i figli direttamente
            for child_name, child_node in node.items():
                process_node(child_node, child_name, "")

    process_node(files)

    if documents:
        collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )

    return len(documents)

def chunk_content(content: str, path: str, chunk_size: int = 1000) -> List[Dict]:
    lines = content.split('\n')
    chunks = []
    current_chunk = []
    current_size = 0

    for line in lines:
        if current_size + len(line) > chunk_size and current_chunk:
            chunks.append({
                "text": f"File: {path}\n\n" + '\n'.join(current_chunk)
            })
            current_chunk = []
            current_size = 0

        current_chunk.append(line)
        current_size += len(line)

    if current_chunk:
        chunks.append({
            "text": f"File: {path}\n\n" + '\n'.join(current_chunk)
        })

    return chunks if chunks else [{"text": f"File: {path}\n\n{content}"}]


def search(project_id: str, query: str, n_results: int = 5) -> List[Dict]:
    try:
        collection = client.get_collection(project_id)
        results = collection.query(
            query_texts=[query],
            n_results=n_results
        )

        docs = []
        for i, doc in enumerate(results['documents'][0]):
            docs.append({
                "content": doc,
                "metadata": results['metadatas'][0][i],
                "distance": results['distances'][0][i] if results.get('distances') else None
            })

        return docs
    except:
        return []


def detect_language(path: str) -> str:
    """Rileva linguaggio dal path"""
    ext_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.jsx': 'javascript',
        '.ts': 'typescript',
        '.tsx': 'typescript',
        '.java': 'java',
        '.go': 'go',
        '.rs': 'rust',
        '.cpp': 'cpp',
        '.c': 'c',
        '.css': 'css',
        '.html': 'html',
        '.json': 'json',
        '.md': 'markdown',
        '.yaml': 'yaml',
        '.yml': 'yaml',
    }

    for ext, lang in ext_map.items():
        if path.endswith(ext):
            return lang
    return 'text'