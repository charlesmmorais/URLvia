# Interface de IA e agentes

## Modelo de operação

O contrato publicado em contracts/tools.json é uma proposta de tools/list do MCP com JSON Schema 2020-12. Há seis pares de exemplos válidos. Na primeira implementação usar MCP 2025-11-25 sobre stdio, negociar a versão em initialize e respeitar notifications/initialized. Usar um SDK compatível para o ciclo JSON-RPC, IDs de solicitação, erros de protocolo e logs em stderr. A execução local pode expor o mesmo contrato em urlvia-agent via um objeto por linha. O nome urlvia sem sufixo permanece reservado à CLI compatível.

A interação não depende de um modelo específico. O host pode ser Claude Code ou outro cliente MCP. Quando existir o executável, configurar no host o comando absoluto urlvia-mcp, sem argumentos de shell. O produto não requer enviar o conteúdo das transferências a um provedor de LLM.

| Ferramenta | Contrato e comportamento exigido |
|---|---|
| urlvia_capabilities | Paginar o catálogo real por perfil. Mostrar opções qualificadas, parciais e indisponíveis, protocolos ativos, motor efetivo e motivos. A forma de cada opção (argumento, repetição, categoria) consta do catálogo estático. Usar a mesma revisão no planejador. |
| urlvia_plan | Consumir a sequência ordenada de URLs e opções longas repetíveis, incluindo next. Preservar o agrupamento em operações. Resolver significado por perfil, validar limites e efeitos, devolver alvos para exibição, problemas e validade. Planejar não abre rede, lê corpos, escreve arquivos ou resolve segredos. |
| urlvia_execute | Receber plan_id e chave de idempotência. O ID fica ligado ao chamador e ao plano imutável. Verificar autorização e validade novamente. Registrar a execução antes do primeiro envio. Repetição da mesma chave e mesmo plano retorna o mesmo run_id; reutilização com plano diferente produz conflito. Deduplicação local não garante efeito único no servidor remoto. |
| urlvia_status | Preservar um resultado por transferência na ordem do plano, mesmo quando termina fora de ordem. Separar falha de transporte, código de saída equivalente e status do protocolo. Para protocolos sem HTTP, http_status é null. Progresso e eventos incrementais podem ser negociados por versão. |
| urlvia_cancel | Cancelamento idempotente. Durante transição, retornar o estado observado; persistir estado terminal e fechar recursos. Depois de envio com efeito incerto, relatar effect_unknown e não reenviar automaticamente. Distinguir cancelamento local de reversão remota. |
| urlvia_read_artifact | Entregar bytes por intervalo, em base64 com limite por chamada. O host autoriza o acesso à referência opaca, inclusive para downloads grandes. Registrar offset seguinte, EOF, retenção e expiração. Impedir acesso cruzado entre chamadores. |

**Representação de todo o curl.** Uma opção do catálogo pode ser representada como {"option":"nome","value":"valor"}, um marcador como {"option":"next"} e um destino como {"url":"https://example.test/"}. O parser tipado verifica aridade e semântica, além de JSON Schema. A ordem, duplicatas e escopo são significativos. Uma referência de artefato ou segredo resolve-se apenas durante execução autorizada. O modelo atual v1 representa texto JSON e referências. Para argumentos POSIX com bytes fora de UTF-8, argumentos compostos com referências e outras formas que perderiam semântica, ampliar o esquema, publicar versão negociável e casos diferenciais antes de qualificar a família. Só anunciar opções que o perfil e a política possam efetivamente executar. Cada capacidade pública de libcurl também precisa de mapeamento para uma operação de agente, um recurso de SDK, ou justificativa explícita quando for exclusiva da ABI, como um ponteiro de callback C.

**Resultados.** Em HTTP 404 com fail ativo: transporte concluído, http_status=404, curl_code=22 e saída de corpo conforme a política. Em DNS malsucedido o status HTTP é null. Um erro depois dos cabeçalhos pode ter transport_ok=false e status conhecido. Em 429, interpretar Retry-After conforme segundos ou data HTTP; manter null se ausente ou inválido. Só reagendar se houver autorização, orçamento e semântica adequada. Ao atingir o limite de corpo, publicar a truncagem, contagem efetiva e se a operação terminou completa. Distinguir o código curl equivalente de erros próprios de contrato, como plano expirado.

**Estado e efeitos.** Estados queued → running → completed/failed/cancelled/effect_unknown. Uma solicitação de cancelamento pode chegar após conclusão; retornar o terminal existente. Um 404 recebido pode encerrar a execução como completed e ter curl_code=22 por transferência. Eventos e logs registram IDs, tempos e bytes necessários ao diagnóstico. Material grande segue em artefatos e o corpo recebido é dado opaco. O agente só pode usar a autoridade concedida pelo host para destinos, arquivos, credenciais, limites e protocolos. A política do host decide a ação em cada redirecionamento e trata opções que referenciam arquivos locais. Credenciais, valores sensíveis de URL, traces e corpos não entram por padrão nos diagnósticos de IA. A CLI compatível mantém seu comportamento documentado no perfil.

## Testes de aceitação a implementar no runtime

| Situação | Resultado esperado |
|---|---|
| Dois pedidos de execução simultâneos com a mesma chave e plano | Um run_id e uma transferência observada no servidor. |
| Mesma chave com outro plano; plano expirado; plano de outro chamador | Erro estruturado e zero envios. |
| Planos com opções repetidas, dois grupos --next e arquivos referenciados | Ordem e escopos preservados; servidor e sistema de arquivos sem alteração durante o planejamento. |
| Conexão interrompida após envio de POST | Estado de efeito incerto quando aplicável e nenhuma repetição automática. |
| Corpo binário maior que o limite; leitura em blocos | Memória limitada, truncagem explícita, base64 reconstituível e offsets corretos. |
| Cancelamento antes, durante e depois da transferência | Estado final consistente, contagem de bytes e recursos liberados. |
| Credencial referenciada e redirecionamento para outra origem | Política reavaliada, valores sensíveis ausentes dos diagnósticos; teste do servidor confirma quais headers recebeu. |
| 200, 304, 404 com e sem fail, 429, timeout e falha TLS | Códigos, estados e metadados por transferência correspondem às observações do oráculo. |
| Servidor MCP em stdio | initialize → initialized → tools/list → tools/call, argumentos inválidos, erro de ferramenta e encerramento testados por cliente independente. |
| Paridade IA entre protocolos | Ao menos um fluxo de descoberta, plano, execução, diagnóstico e artefato para cada protocolo qualificado; tratamento de upload, download e opções dependentes de backend. |

Os testes atuais em tests/contracts.py verificam exemplos e rejeições estruturais. Os testes desta tabela exigem implementação e instrumentação do runtime. Testar caixas-pretas separadamente para distinguir credencial inválida, falha de transporte, erro de protocolo MCP e resultado normal do serviço remoto.

[Especificação de ferramentas MCP](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) · [Ciclo da conexão](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) · [Instruções de projeto do Claude Code](https://code.claude.com/docs/en/memory)
