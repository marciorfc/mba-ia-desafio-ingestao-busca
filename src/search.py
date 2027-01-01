PROMPT_TEMPLATE = """
CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""

from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
import os
from dotenv import load_dotenv

load_dotenv()

def search_prompt():
    embeddings = OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL"), check_embedding_ctx_length=False,)

    store = PGVector(
            connection=os.getenv("DATABASE_URL"),
            collection_name=os.getenv("PG_VECTOR_COLLECTION_NAME"),
            embeddings=embeddings,
            use_jsonb=True
        )

    def retrieve_context(question):
        if not isinstance(question, str) or not question.strip():
            raise ValueError("A pergunta deve ser um texto não vazio.")

        results = store.similarity_search_with_score(question, k=10)
        context = "\n\n".join(document.page_content for document, _ in results)
        return {"contexto": context, "pergunta": question}

    prompt = PromptTemplate.from_template(PROMPT_TEMPLATE)
    return RunnableLambda(retrieve_context) | prompt
