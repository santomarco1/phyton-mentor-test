import os
from typing import Dict, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from .vectorstore import search, index_codebase

# LLM
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    api_key="apikey"  ,
    base_url="url",
    model="Claude-Sonnet-4.6",
)

ANALYSIS_PROMPT = """Sei un senior software engineer che analizza codebase.
Analizza il seguente progetto e fornisci:

1. **Overview**: Cosa fa questo progetto, tecnologie usate
2. **Struttura**: Come è organizzato il codice
3. **Statistiche**: Conta file per tipo, linee di codice stimate
4. **Problemi**: Potenziali bug, security issues, code smells
5. **Suggerimenti**: Come migliorare il codice

Rispondi in JSON con questa struttura:
{
    "overview": {
        "description": "...",
        "main_language": "...",
        "framework": "...",
        "technologies": ["...", "..."]
    },
    "stats": {
        "total_files": 0,
        "total_lines": 0,
        "by_language": {"python": 5, "javascript": 3}
    },
    "issues": [
        {"severity": "error|warning|info", "title": "...", "description": "...", "file": "..."}
    ],
    "suggestions": ["...", "..."],
    "architecture": "..."
}
"""

MENTOR_PROMPT = """Sei un mentor esperto di programmazione. Stai aiutando uno sviluppatore a capire un codebase.

CONTESTO DEL PROGETTO:
{analysis}

CODICE RILEVANTE:
{context}

CRONOLOGIA CHAT:
{chat_history}

Rispondi in modo chiaro e didattico. Se parli di codice specifico, cita il file.
Aiuta l'utente a capire non solo il "cosa" ma anche il "perché" delle scelte architetturali.
"""


async def analyze_codebase(files: Dict, project_id: str, on_progress=None) -> Dict:

    if on_progress:
        await on_progress("indexing", 20)

    num_chunks = index_codebase(project_id, files)

    if on_progress:
        await on_progress("analyzing", 50)

    file_summary = extract_file_summary(files)

    if on_progress:
        await on_progress("generating", 80)

    messages = [
        SystemMessage(content=ANALYSIS_PROMPT),
        HumanMessage(content=f"Ecco la struttura del progetto:\n\n{file_summary}")
    ]

    response = await llm.ainvoke(messages)

    # Step 4: Parse JSON response
    if on_progress:
        await on_progress("complete", 100)

    try:
        import json
        # Estrai JSON dalla risposta
        content = response.content
        start = content.find('{')
        end = content.rfind('}') + 1
        analysis = json.loads(content[start:end])
        analysis['indexed_chunks'] = num_chunks
        return analysis
    except:
        return {
            "overview": {"description": response.content},
            "stats": {"total_files": 0},
            "issues": [],
            "suggestions": [],
            "indexed_chunks": num_chunks
        }


async def chat_with_mentor(
        query: str,
        project_id: str,
        analysis: Dict,
        chat_history: List[Dict]
) -> str:

    relevant_docs = search(project_id, query, n_results=5)
    context = "\n\n---\n\n".join([doc['content'] for doc in relevant_docs])

    history_str = "\n".join([
        f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}"
        for m in chat_history[-10:]  # ultimi 10 messaggi
    ])

    system = MENTOR_PROMPT.format(
        analysis=str(analysis),
        context=context if context else "Nessun codice specifico trovato",
        chat_history=history_str if history_str else "Nessun messaggio precedente"
    )

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=query)
    ]

    response = await llm.ainvoke(messages)
    return response.content


def extract_file_summary(files: Dict, max_lines: int = 50) -> str:
    summary_parts = []

    def process_node(node: Dict, name: str = "root", depth: int = 0):
        indent = "  " * depth

        if node.get('type') == 'folder':
            summary_parts.append(f"{indent}📁 {name}/")
            children = node.get('children', {})
            for child_name, child_node in children.items():
                process_node(child_node, child_name, depth + 1)
        elif node.get('type') == 'file':
            summary_parts.append(f"{indent}📄 {name}")
            if node.get('content'):
                lines = node['content'].split('\n')[:max_lines]
                preview = '\n'.join(lines)
                if len(node['content'].split('\n')) > max_lines:
                    preview += f"\n... ({len(node['content'].split(chr(10)))} linee totali)"
                summary_parts.append(f"```\n{preview}\n```\n")
        else:
            for child_name, child_node in node.items():
                process_node(child_node, child_name, depth)

    process_node(files)
    return '\n'.join(summary_parts)