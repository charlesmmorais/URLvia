# Contrato técnico de implementação

## Perfis e escopo de paridade

Usar como alvos versionados o upstream 8.23.0 e o pacote Debian 8.14.1-2+deb13u7. A amostra upstream local é um build HTTP em Linux x86-64. O inventário Debian tem OpenSSL, HTTP/2, HTTP/3 e 29 esquemas de URL. Uma nova versão, backend TLS, resolvedor ou plataforma exige um novo perfil. Completar os perfis Linux x86-64 e ARM64, macOS e Windows x64/ARM64, builds estáticos e dinâmicos, conforme forem qualificados. A declaração geral deve acompanhar o mapa explícito de combinações cobertas e pendentes.

O contrato observável inclui opções antigas e aliases suportados pela versão, macros públicas, estruturas, parâmetros, ordem e combinações, códigos de erro, arquivos e ambiente. Tratar as opções descontinuadas conforme o comportamento do binário de referência, inclusive as sem efeito que ele ainda aceita. Meta de integração envolve duas personalidades: CLI compatível para scripts e API declarativa para agentes. O adaptador MCP não altera saída, prompts ou progresso dos scripts.

## Componentes e fronteiras

| Componente a construir | Responsabilidade e decisão de projeto |
|---|---|
| CLI urlvia | Parser compatível com curl, inclusive opções agrupadas, negadas, repetidas, nomes curtos, --next, posição de -q, --config, stdin, globbing e múltiplas URLs. Preservar bytes de argumentos por plataforma. Usar testes para decidir quando substituir clap. |
| urlvia-core | Representação ordenada das operações e de seus escopos global/local. Motor orientado a eventos com handles, transferências, pool de conexões, DNS, relógio, cancelamento, pausa e fluxo de dados com memória limitada. CLI e agentes consomem o mesmo motor. |
| Transportes e protocolos | Isolar DNS, socket e TLS. Qualificar HTTP/1.1, HTTP/2 e HTTP/3; proxies HTTP(S)/SOCKS, túnel, autenticação, redirects, cookies, cache, HSTS e alt-svc segundo build. Avançar por famílias: arquivos, FTP(S), SSH/SCP/SFTP, correio, LDAP, WebSocket e os demais esquemas do perfil. |
| Camada de apresentação | Reproduzir stdout/stderr, bytes e ordem de cabeçalhos, nomes e substituição de arquivos, progress meter em TTY, write-out, trace, exit codes e tratamento de pipe interrompido. Executar integração com TTY e pipe separadamente. |
| Biblioteca de compatibilidade | Expor C ABI: easy, multi, share, MIME, URL, headers, WebSocket, callbacks, alocadores e API legada conforme build. Uma camada C variádica mínima pode passar tipos validados a Rust; isolar unsafe e documentar suas invariantes. |
| Interface de agentes | Planejamento, autorização, execução e eventos/consulta. Manter o catálogo de capacidades na mesma fonte do parser. Identificar implementação parcial e indisponibilidade por build. JSON e MCP usam os mesmos modelos. |

O cliente HTTP bloqueante de partida permite validar a CLI. Antes de fazer dele a base da biblioteca, provar multi_socket_action com sockets e timers definidos pelo chamador, pausas em callbacks e reutilização de conexão. Evitar uma thread por transferência como solução implícita para a interface multi. Medir desempenho, memória e latência de cancelamento usando a mesma carga e o mesmo TLS da referência.

## Ordem de entregas e evidências

| Marco | Entradas | Saída verificável |
|---|---|---|
| M1. 404 ponta a ponta | Caso 24, contrato status, servidor local | Runner confirma o 24; CLI conserva 22/stderr/stdout e solicitação na rede; agente recebe transport_ok=true, http_status=404 e curl_code=22 quando fail está ativo. Sem fail, a mesma resposta leva curl_code=0. |
| M2. CLI e HTTP básico | Casos 1, 14, 24, 49, configuração, redirecionamento | Os quatro passam no runner oficial. Ensaios adicionais cobrem múltiplas URLs, ordem, bytes binários, streams, erros, limites e nomes de arquivo. |
| M3. ABI mínima e eventos | tests/abi.py, consumidores C, programa de socket/timer | Os mesmos binários pré-compilados carregam a candidata. Callbacks preservam lifetime e retorno; pausa, remoção de handle ativo e cancelamento deixam recursos íntegros. |
| M4. IA com paridade de acesso | Catálogo, JSON, tools/list, tools/call | As seis operações funcionam em stdio. Opções qualificadas são representáveis com ordem e repetição. Testes de runtime aprovam efeitos, retry, isolamento e resposta parcial. |
| M5. Protocolos e plataformas | Inventários, fixtures, API de recursos de cada build | Cobertura por família, backend e plataforma, incluindo diferenças ELF/PE/Mach-O e LP64/LLP64. Testar assinatura/exportação, layout e alinhamento das estruturas, includes, pkg-config, curl-config e empacotamento. |
| M6. Substituição e continuidade | Scripts reais e aplicações de referência | Ensaiar instalação lado a lado, atualização e rollback. Para vínculo dinâmico comprovar a biblioteca carregada. Para vínculo estático registrar nova vinculação e distribuição. Acompanhar alterações upstream. |

## Medição de compatibilidade

Cada registro de execução identifica revisão da candidata, versão e SHA-256 upstream, perfil, motor, fixture, comando, saída e motivo de skip/bloqueio. O denominador inclui todos os itens aplicáveis; “a classificar” impede a declaração final. A aprovação de 100% exige matriz completa, zero pendências aplicáveis, zero divergências incompatíveis conhecidas, evidência funcional por interface e consumidor e revisão das interações. Passar em todos os testes conhecidos é necessário para o perfil e não demonstra equivalência para todas as entradas concebíveis. Não misturar contagem de opções, funções, protocolos e testes em um percentual único.

Para os testes de CLI capturar entrada, saída e erro binários, código/sinal, HTTP observado, conteúdo criado em disco e efeitos no servidor. Normalizar apenas diferenças previstas no caso como porta efêmera, relógio ou caminho temporário. Para a ABI incluir símbolos versionados reais, convenção de chamada, tipos variádicos e estruturas públicas. Comparar também handles incompletos, transferências concorrentes, falta de recurso, timeouts e término antecipado. Voltar ao código de distribuição do curl quando manual e comportamento empírico divergirem; registrar a decisão por perfil.

**CI proposta.** A cada alteração: fmt, build --locked, testes de unidade e regressão, contratos, 12 cenários locais e a fatia upstream qualificada. Em rotina ampliada: suítes por protocolos e backends, sanitizadores nas fronteiras nativas, teste de recursos e comparação de desempenho. Em lançamento: matriz de plataformas, consumidores binários, pacote instalado, rollback e manifesto de evidência. Uma regressão antes aceita bloqueia a promoção desse perfil.

## Fontes e proveniência

[Manual do curl](https://curl.se/docs/manpage.html), [ABI de libcurl](https://curl.se/libcurl/abi.html), [release 8.23.0](https://github.com/curl/curl/tree/curl-8_23_0), [formato das fixtures](https://github.com/curl/curl/blob/curl-8_23_0/docs/tests/FILEFORMAT.md), [executor](https://github.com/curl/curl/blob/curl-8_23_0/docs/runtests.md). O índice de APIs aponta para a documentação da versão fixada; confira include/curl/ e docs/libcurl/symbols-in-versions para macros e históricos. A cópia das quatro fixtures preserva COPYING do upstream.
