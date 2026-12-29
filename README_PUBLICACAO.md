# Kingshot Reino 148 - Automação

1. Extraia este ZIP e envie os arquivos e a pasta `.github` para a raiz do repositório `MMazzui/kingshot-148`, na branch `main`. Não envie o ZIP sem extrair.
2. Acesse **Settings > Secrets and variables > Actions > New repository secret**. Nome: `MIGHTPULSE_API_KEY`. Valor: sua chave `kss_...`. Nunca coloque a chave no código.
3. Em **Settings > Actions > General > Workflow permissions**, permita **Read and write permissions** se o workflow não conseguir fazer push.
4. Em **Actions > Atualizar Kingshot Reino 148 > Run workflow**, execute uma vez manualmente e acompanhe os logs.
5. GitHub Pages continua em **Deploy from a branch > main > /(root)**. O endereço permanece `https://mmazzui.github.io/kingshot-148/`.

Agenda: 06:17 e 18:17, horário de São Paulo. O GitHub pode atrasar ou ocasionalmente pular execuções agendadas.

Fontes de FIDs: lista inicial do Excel e do histórico, complementada pelos rosters públicos de BRT, CJs e BTS. Os registros de quem saiu das três alianças são preservados no histórico, mas novas coletas dessas contas não são acrescentadas. O dashboard principal ainda mostra o último registro histórico, inclusive ex-membros; um filtro de membros atuais exigiria tratamento adicional.

Histórico: mantém múltiplas coletas no mesmo dia. Dados da Prova Mística passam a ser coletados a partir da primeira execução bem-sucedida; não são inventados para datas antigas.

Limitação: nenhuma requisição à API real foi executada neste pacote, pois não foi fornecida a chave. Verifique os logs da primeira execução, especialmente a estrutura de `ranks` e `members` retornada pela API.
