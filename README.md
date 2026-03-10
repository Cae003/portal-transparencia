# portal-transparencia

## Observação sobre dependências institucionais

Este projeto utiliza a biblioteca **DataHelper**, uma ferramenta interna utilizada no Tribunal de Contas da União (TCU) para abstração de acesso a dados e integração com bancos institucionais.

Por se tratar de uma biblioteca de uso restrito, ela **não está incluída neste repositório**. Portanto, o projeto não poderá ser executado integralmente sem essa dependência.

O objetivo desta versão pública é demonstrar a arquitetura da solução, incluindo:

* processamento de documentos PDF
* geração de embeddings
* indexação vetorial com FAISS
* recuperação de contexto
* análise utilizando Large Language Models (LLMs)

Todos os dados institucionais, credenciais e documentos confidenciais foram removidos.

### 1) Criação do arquivo portal-transparencia.properties
Para que o projeto funcione corretamente, é necessário criar um arquivo chamado portal-transparencia.properties. Esse arquivo contém configurações essenciais, como o caminho do Oracle Instant Client, o ambiente de execução e chaves de API.

Atenção: o arquivo deve estar na raiz do projeto (ou no diretório esperado pelo seu código).
Sem esse arquivo, o sistema não será capaz de inicializar corretamente.

Exemplo de conteúdo:
```bash
[CONFIGURACAO]
# Caminho completo para o Oracle Instant Client
drive=C:\\Users\\SeuUsuario\\Documents\\oracle_cliente\\instantclient_21_18

# Chave da API (por exemplo, para uso com OpenAI)
apikey_GPT=sua_chave_api_aqui

# Ambiente de execução
ambiente=desenv

# Caminho completo para o Driver do Browser Edge
driver_edge=C:\\Users\\SeuUsuario\\Documents\\Drivers\\msedgedriver.exe

# Configuração do score máximo do Avaliador BTCU
score_max_btcu=0.45
```
Importante:

Use \\ no caminho quando estiver usando Windows.

Nunca versionar ou compartilhar esse arquivo em repositórios públicos.

Se sua aplicação usa ConfigParser, verifique se os campos estão sendo lidos da seção correta (ex: [DEFAULT]).


### 2) Pré configuração do Pip para pegar a Datahelper correta

Para a instalação das bibliotecas do TCU é necessário adicionar o repositório PyPI interno do Tribunal.

Como esses comandos alteram o **pip** global, elas só precisam ser realizadas um única vez no seu ambiente de desenvolvimento.

**Atenção:** ative seu ambiente para executar os comandos a seguir.

Para adicionar o repositório pip inteno do TCU:

```bash
python -m pip config set global.extra-index-url https://pip.cpic.tcu.gov.br/simple/
```

Para evitar problemas com certificados:

```bash
python -m pip config set global.trusted-host "pypi.org files.pythonhosted.org pypi.python.org pip.cpic.tcu.gov.br"
```

Atualize o pip dentro do seu ambiente:
```bash
python -m pip install --upgrade pip
