import os

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

from search import search_prompt


def main():
    load_dotenv()

    try:
        # Contrato: recebe a pergunta como string e retorna o prompt com o contexto.
        prompt_chain = search_prompt()
        if prompt_chain is None:
            print("Não foi possível iniciar o chat. Implemente search_prompt em src/search.py.")
            return

        model_name = os.getenv("OPENAI_MODEL")
        if not model_name:
            print("Configure OPENAI_MODEL no arquivo .env com o modelo de chat desejado.")
            return

        model = ChatOpenAI(model=model_name)
        chain = prompt_chain | model | StrOutputParser()
    except Exception:
        print("Não foi possível iniciar o chat. Verifique a configuração do modelo e da busca.")
        return

    print("Faça sua pergunta (digite 'sair' para encerrar):")

    while True:
        try:
            question = input("PERGUNTA: ").strip()
            if question.lower() in {"sair", "exit", "quit"}:
                break
            if not question:
                continue

            try:
                answer = chain.invoke(question)
            except Exception:
                print("Não foi possível consultar o documento. Verifique a configuração e a conexão e tente novamente.")
            else:
                print(f"RESPOSTA: {answer}")
            print("\n---\n")
        except (EOFError, KeyboardInterrupt):
            print()
            break


if __name__ == "__main__":
    main()
