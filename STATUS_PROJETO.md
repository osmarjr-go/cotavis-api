# CotaVis — Status do Projeto (PI-1)

Resumo para repassar ao grupo e ao professor: onde o projeto está hoje e o que evoluiu desde a última apresentação.

## Contexto

Projeto Integrador I (Tecnologia em IA, SENAI FATESG): sistema de apoio à leitura de cotas em réguas fluviométricas por visão computacional, mantendo o observador humano no processo (human-in-the-loop). O trabalho está dividido em duas frentes: o app mobile **CotaVis** (minha parte) e o **pipeline de visão computacional** (YOLO + OCR, do grupo).

## 1. App CotaVis — o que já está pronto

- Stack: Expo/React Native (SDK 58), TypeScript. Instalado via APK gerado pelo EAS Build, testado em tablet Android físico.
- Telas completas e funcionais: Início, Captura (câmera real), Processando, Confirmação (leitura normal, ondulação e situação especial), Histórico, Detalhe/Rastreabilidade e Reportar problema.
- Backend: FastAPI + PostgreSQL, hospedado no Render.com (nuvem). As fotos ficam salvas como dado binário dentro do próprio banco — não em arquivo solto no servidor.
- A "IA" por trás da estimativa ainda é um mock determinístico (a mesma foto sempre gera o mesmo resultado), já que o pipeline de visão computacional de verdade ainda não está plugado no app. O formato da resposta, porém, já é o definitivo (seção 5.4 do documento técnico) — isso facilita a troca futura sem precisar mexer no app.

## 2. Evoluções mais recentes

- **Fila offline-first de verdade**: o app funciona sem internet — em modo avião, a captura continua, fica guardada no próprio aparelho (foto + dados) como "pendente" e sincroniza sozinha, sem perder nada, assim que a conexão volta.
- **App 100% standalone**: deixou de depender do notebook. A instalação do APK baixa direto dos servidores da Expo (não do notebook), e o backend já está na nuvem (Render) — então o app funciona com o notebook desligado, só com o tablet e uma internet própria (wi-fi ou dados).
- **Endpoint novo `/leituras/{id}/motor-ia`**: mostra, isolado, a resposta exata que o "motor de IA" devolve, já no formato oficial do documento técnico — serve de prova ao vivo do contrato de dados, mesmo antes do pipeline real estar integrado.
- **Prova de persistência real**: dá para abrir a foto de qualquer leitura direto pela API, puxando do banco de dados (não de um arquivo no servidor).
- **Endpoint de limpeza para testes** (`/admin/limpar-testes`): apaga tudo do banco de uma vez, só para a fase de testes — permite repetir a validação do zero quantas vezes forem necessárias antes da apresentação.
- **Ajustes de usabilidade**: mensagens de erro mais claras para o observador (em vez de mensagens técnicas do sistema), e correção visual da foto na tela de Detalhe (estava cortada em formato panorâmico; agora aparece inteira, em retrato).
- **Login real + tela de Perfil**: a tela inicial deixou de ser um login fake — agora valida matrícula/senha de verdade contra um cadastro de observadores (feito pela API, já que o observador vem do sistema da ANA, não de um cadastro dentro do app). A sessão fica salva no aparelho; a tela de Perfil mostra os dados do observador logado e permite sair.

### Checklist já validado

- Captura offline → aparece como "Pendente" → sincroniza sozinha quando a internet volta
- Funciona com o notebook desligado, só o tablet com internet própria
- Foto confirmada realmente salva no banco de dados (prova via API)
- Contrato JSON do Motor de IA batendo com o documento técnico

## 3. Pipeline de Visão Computacional (YOLO + OCR)

- Pipeline real e funcional, separado do app: ensemble YOLO11n/YOLO11s/YOLO26n (via Weighted Boxes Fusion) + PaddleOCR, rodando em dois processos (dois ambientes Python).
- Validado de ponta a ponta, sem GPU: encontrou a régua numa foto real e leu 26 marcações de centímetro corretamente, em cerca de 16 minutos por foto em CPU.
- Durante a validação, resolvidos alguns problemas comuns de ambiente (conflito de versão do OpenCV, dependência faltando) — já documentados, não é mais um bloqueio.

## 4. Ponto em aberto

O pipeline real hoje só devolve **candidatos** de detecção para revisão humana — nunca calcula sozinho a cota final (esse campo sempre vem vazio). Isso é diferente do contrato que já está mockado na API do app, que sempre devolve uma cota calculada. Ainda falta decidir como reconciliar os dois formatos antes de integrar o pipeline de verdade no app — é o próximo passo técnico importante, ainda não iniciado.

## 5. Segurança (login dos observadores)

- Senha nunca fica em texto puro no banco: hash PBKDF2-HMAC-SHA256 com salt aleatório por observador (200.000 iterações), só com biblioteca padrão do Python — sem depender de nenhuma lib extra.
- Cadastro exige senha "forte" (mínimo 8 caracteres, com letra e número) — validado pela própria API antes de gerar o hash.
- Bloqueio temporário da conta após 5 tentativas de senha erradas seguidas (15 minutos), pra dificultar um ataque de força bruta.
- Injeção de SQL não é um risco nesta aplicação: todo acesso ao banco passa pelo SQLAlchemy (ORM) com parâmetros amarrados — não existe, em nenhum lugar do código, SQL montado por concatenação de texto.
- Autenticação em dois fatores (2FA) foi avaliada e fica combinada como próximo passo (fora do escopo deste PI, pelo prazo) — a base já fica pronta pra isso quando for priorizado num próximo período.

## 6. Para a apresentação

Já existe um guia de demonstração (`GUIA_APRESENTACAO.md`) cobrindo as três provas que a demonstração ao vivo precisa mostrar:

1. O app funciona sem internet e sincroniza sozinho quando ela volta.
2. O app funciona de forma independente, sem depender do notebook.
3. A foto foi realmente salva num banco de dados, e a "IA" já fala exatamente o formato de dados definido no documento técnico.
