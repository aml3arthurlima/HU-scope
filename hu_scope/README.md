# Filtro de alunos HU

Aplicativo local para combinar vários CSV/Excel de alunos, filtrar cadastros e exportar uma planilha menor. O processamento acontece no computador em que o aplicativo é iniciado; o servidor é limitado a `127.0.0.1` pelo arquivo `Iniciar_Filtro.bat`.

## Instalação no Windows

1. Instale Python 3.10 ou superior.
2. Abra o PowerShell nesta pasta.
3. Instale as dependências:

   ```powershell
   python -m pip install -r .\requirements.txt
   ```

4. Inicie com duplo clique em `Iniciar_Filtro.bat`, ou rode:

   ```powershell
   python -m streamlit run .\app.py --server.address 127.0.0.1 --server.port 8501
   ```

5. Abra `http://127.0.0.1:8501` caso o navegador não abra automaticamente.

## Usar

1. Carregue um ou mais arquivos `.csv`, `.xlsx` ou `.xls`.
2. Confira o mapeamento de colunas sugerido para cada arquivo. Os nomes podem variar; os dados são alinhados aos campos de atividade de ensino, curso, nome, matrícula, CPF, e-mail, telefone e semestre.
3. Filtre por atividade, curso, nome ou identificadores, e semestre. Os identificadores são pesquisados sem pontuação.
4. Confira a prévia e baixe o resultado em Excel ou CSV.

Matrícula, CPF, e-mail e telefone ficam ocultos na prévia e são removidos do arquivo exportado por padrão. O app permite mostrá-los na tela ou manter esses campos na exportação se isso for necessário e autorizado. Use arquivos de alunos apenas em computador e pastas com acesso apropriado, e revise o arquivo final antes de compartilhá-lo.

## Limitações

- O reconhecimento automático de colunas é uma sugestão; revise o mapeamento em cada arquivo.
- Arquivos CSV são lidos com UTF-8 e, como alternativa, Windows-1252. O separador é detectado automaticamente.
- Quando CPF ou matrícula vierem como número no Excel, zeros iniciais podem já ter sido perdidos pelo arquivo de origem.
- A importação não grava os dados em banco. Eles permanecem na memória da sessão enquanto o app está aberto.
