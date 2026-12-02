# Integração social — TikTok Discovery

Estado: código preparado, sem autorização ou teste real. Nenhuma conta conectada por este módulo. Não contratar anúncios nem serviços pagos.

Documentação: https://business-api.tiktok.com/portal/ ; https://business-api.tiktok.com/portal/docs?id=1825119032526849 (hashtags). Música: Discovery API > Get popular tracks from the Commercial Music Library. A CML não é o ranking geral de áudios do TikTok.

1. Solicite acesso de desenvolvedor e às operações Discovery, com os termos aplicáveis, em TikTok for Business. Não é garantida a aprovação. Para hashtags, o token e advertiser_id precisam de autorização; para músicas, token orgânico e business_id (open_id). Não compartilhe tokens no chat.
2. Para uso local, configure no ambiente TIKTOK_ADS_TOKEN, TIKTOK_ADVERTISER_ID, TIKTOK_ORGANIC_TOKEN e TIKTOK_BUSINESS_ID conforme a autorização concedida. Execute python social_collector.py. O resultado social.private.json é local e não deve ser publicado. Importe-o no painel pelo seletor de arquivo.
3. Para automatizar em GitHub Actions, somente após confirmar que as condições da API permitem a divulgação pública dos agregados e o proprietário autorizar: armazene os quatro valores em Settings > Secrets and variables > Actions > Secrets. Crie a variável TIKTOK_PUBLIC_DATA_APPROVED com valor yes apenas após essa confirmação. A automação usa somente agregados permitidos; a resposta original, token, identificadores de conta, URLs de preview e dados de perfil nunca são escritos.
4. Remova a variável para interromper futuras coletas públicas. Isso não apaga commits anteriores; por isso, não ative para qualquer dado restrito.
5. As medidas posts e views são da janela móvel de 7 dias no Brasil, não totais acumulados. Não serão usadas como taxa horária de crescimento. As altas são diferenças de posições observadas, e não probabilidades de viralização.

Instagram e Threads: ainda dependem de autorização, revisão e escopo das APIs da Meta. Não implementamos contagens fictícias nem importamos dados privados para Pages.
