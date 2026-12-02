# Meta: Instagram e Threads
Implementação experimental, somente leitura, sem autorização real validada. Não usa API paga de terceiros. Não coloque tokens no navegador, no chat ou no repositório público.
- Meta for Developers: https://developers.facebook.com/apps/
- Instagram: API com Facebook Login, conta profissional vinculada à página e permissões de acesso a conteúdo público/hashtag concedidas. Consulte os requisitos atuais e limites de hashtags distintas. A API com Instagram Login não substitui o recurso de busca de hashtags.
- Threads: app Meta com caso de uso Threads, autorização do perfil e permissão threads_keyword_search aprovada para pesquisa pública. https://www.postman.com/meta/threads/request/34203612-b3b2c12a-7ce6-4d86-a3c6-6d31e3b66ea1
- Local: configure META_IG_TOKEN, META_IG_USER_ID, META_GRAPH_VERSION (versão suportada indicada no painel Meta) e/ou META_THREADS_TOKEN como variáveis de ambiente privadas. Não use tokens em comandos que ficam no histórico.
- Execute python meta_collector.py lifestyle moda praia --network both. Limite local de 10 consultas por execução; respeite também os limites de cada conta e app.
- Importe meta.private.json no menu Social > Instagram e Threads. O arquivo permanece local e em memória na aba. Não há upload. Não execute o coletor em CI público.
- Os resultados são amostras de até 25 posts por termo, sem paginação e sem confirmação geográfica. Contagens ausentes não são zero. Não representam total de publicações, alcance, ranking viral ou probabilidade de viralizar. Antes de armazenar ou redistribuir dados, confirme os termos e políticas aplicáveis.
- Para coleta automática privada pelo celular, precisaremos de backend com autenticação e armazenamento privado. Nenhuma conexão de conta ou custo foi ativado.
