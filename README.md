# Ingestão e Busca Semântica com LangChain e PostgreSQL

Aplicação de perguntas e respostas sobre um PDF pelo terminal. O projeto utiliza LangChain, embeddings da OpenAI e PostgreSQL com pgVector para recuperar trechos do documento e montar o contexto enviado ao modelo de linguagem.

O prompt orienta o modelo a responder somente com base nos trechos recuperados. Quando a informação não está explicitamente no contexto, a resposta esperada é:

> Não tenho informações necessárias para responder sua pergunta.

## Pré-requisitos

- Python 3.10 ou superior e suporte a ambientes virtuais (`venv`).
- Docker e Docker Compose.
- Chave de API da OpenAI com acesso a um modelo de embeddings e a um modelo de chat.
- Arquivo PDF com texto extraível. O projeto não implementa OCR para páginas digitalizadas.
- Conexão com a internet para instalar dependências e acessar a API.

## Estrutura do projeto

```text
├── docker-compose.yml    # PostgreSQL com pgVector e criação da extensão vector
├── requirements.txt      # Dependências Python
├── .env.example          # Modelo das variáveis de ambiente
├── src/
│   ├── ingest.py         # Leitura do PDF e armazenamento dos embeddings
│   ├── search.py         # Busca dos trechos e montagem do prompt
│   └── chat.py           # Interação pelo terminal e chamada ao modelo de chat
├── document.pdf          # Documento usado na ingestão
└── README.md
```

## Instalação

Abra um terminal na raiz deste repositório. Todos os comandos a seguir devem ser executados nesse diretório.

Crie e ative o ambiente virtual:

```bash
python3 -m venv venv
source venv/bin/activate
```

No Windows, com PowerShell, a ativação é feita com:

```powershell
.\venv\Scripts\Activate.ps1
```

Instale as dependências e copie o modelo de configuração:

```bash
python -m pip install -r requirements.txt
cp .env.example .env
```

No PowerShell, use `Copy-Item .env.example .env` para copiar o arquivo.

## Configuração

Edite o `.env` com os valores do seu ambiente:

```dotenv
OPENAI_API_KEY=sua-chave-da-openai
OPENAI_MODEL=nome-do-modelo-de-chat
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/rag
PG_VECTOR_COLLECTION_NAME=documentos
PDF_PATH=./document.pdf
```

Substitua `nome-do-modelo-de-chat` pelo identificador de um modelo disponível na sua conta. O valor apresentado é um marcador, não um modelo válido.

| Variável | Finalidade |
| --- | --- |
| `OPENAI_API_KEY` | Autenticação na API da OpenAI. |
| `OPENAI_MODEL` | Modelo de chat que gera as respostas. |
| `OPENAI_EMBEDDING_MODEL` | Modelo usado para vetorizar o documento e as perguntas. |
| `DATABASE_URL` | Conexão com o PostgreSQL. O exemplo corresponde ao Docker Compose do projeto. |
| `PG_VECTOR_COLLECTION_NAME` | Nome da coleção compartilhada pela ingestão e pela busca. |
| `PDF_PATH` | Caminho do PDF, relativo ao diretório de execução ou absoluto. |

A implementação utiliza OpenAI. As chamadas de ingestão e consulta consomem a API conforme as condições da sua conta. O arquivo `.env` está incluído no `.gitignore`; mantenha suas credenciais fora do repositório.

## Execução

### 1. Iniciar o banco de dados

Com o Docker em execução:

```bash
docker compose up -d
docker compose ps -a
```

Aguarde o serviço `postgres` ficar com o status `healthy`. O serviço `bootstrap_vector_ext` cria a extensão `vector` e deve terminar com código `0` (`Exited (0)`). Esse encerramento é esperado.

O banco fica disponível em `localhost:5432`, com usuário `postgres`, senha `postgres` e banco `rag`, conforme o `docker-compose.yml`.

Para consultar os logs de inicialização:

```bash
docker compose logs postgres bootstrap_vector_ext
```

### 2. Ingerir o PDF

Coloque o documento no caminho configurado em `PDF_PATH` e execute:

```bash
python src/ingest.py
```

O script lê o PDF, divide o texto, gera os embeddings e armazena os trechos e seus metadados na coleção configurada. Ao concluir o armazenamento, imprime os chunks e metadados no terminal.

A ingestão deve ser feita antes da primeira consulta. Para consultar novamente o mesmo documento, basta iniciar o banco e abrir o chat; não é necessário repetir a ingestão.

### 3. Iniciar o chat

```bash
python src/chat.py
```

Digite uma pergunta por vez após `PERGUNTA:`. O programa recupera até 10 trechos relevantes, monta o prompt e exibe a resposta em `RESPOSTA:`.

Exemplo ilustrativo, supondo que o PDF contenha o faturamento informado:

```text
Faça sua pergunta (digite 'sair' para encerrar):
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

---

PERGUNTA: Qual é a capital da França?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.

---

PERGUNTA: sair
```

Para encerrar, digite `sair`, `exit` ou `quit`, ou pressione Ctrl+C. O chat também encerra ao receber o fim da entrada (Ctrl+D em Linux/macOS). Cada pergunta é processada de forma independente, sem histórico de conversa.

### 4. Parar o banco

```bash
docker compose down
```

Os dados permanecem no volume `postgres_data` e estarão disponíveis na próxima inicialização.

## Funcionamento

Na ingestão, `PyPDFLoader` extrai o texto e `RecursiveCharacterTextSplitter` divide os documentos. `OpenAIEmbeddings` gera os vetores e `PGVector` os persiste no PostgreSQL.

Na consulta, `search_prompt()` prepara a busca. A cada pergunta, a chain executa `similarity_search_with_score(question, k=10)`, concatena os textos recuperados e preenche o prompt com o contexto e a pergunta. O CLI conecta essa etapa ao `ChatOpenAI` e ao `StrOutputParser`, retornando o texto da resposta.

O prompt inclui as regras do exercício: usar apenas o contexto, não inventar informações, não recorrer a conhecimento externo e não produzir opiniões ou interpretações além do texto.



## Solução de problemas

| Situação | O que verificar |
| --- | --- |
| `ModuleNotFoundError` | Ative o ambiente virtual e instale `requirements.txt`. |
| PDF não encontrado | Confira `PDF_PATH` e execute os scripts a partir da raiz do projeto. |
| Falha ao conectar ao PostgreSQL | Confira `DATABASE_URL`, o status do Docker Compose e se a porta `5432` está disponível. |
| Extensão `vector` indisponível | Consulte os logs de `bootstrap_vector_ext` e verifique se terminou com código `0`. |
| Chat não inicia | Confira as variáveis do `.env`, a chave da API, o modelo de chat e a conexão com o banco. |
| Falha durante a consulta | Confira a conexão com o banco e com a API, o acesso aos modelos e os limites da conta. |
| Resposta sem informações do documento | Confira se a ingestão foi concluída e se a busca usa a mesma conexão, coleção e modelo de embeddings. |
| Incompatibilidade de dimensão dos vetores | Verifique se o modelo de embeddings foi alterado depois da ingestão. |

Use o mesmo modelo de embeddings na ingestão e na busca. Ao trocar esse modelo, recrie o armazenamento vetorial compatível e refaça a ingestão; mudar somente o `.env` não converte os vetores existentes.

Ao substituir o PDF ou alterar a divisão dos chunks, use uma coleção limpa para evitar trechos antigos nos resultados. O script atual não remove automaticamente os trechos que deixaram de existir no documento.
