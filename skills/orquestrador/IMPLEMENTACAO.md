# Implementação (referência dos executores)

Leitura sob demanda dos perfis `exec-1..3`. O ticket/spec e o handoff definem **o quê**; aqui fica o **método** de execução.

## Ciclo

1. **Ler o ticket e a spec:** identifique objetivo, `Demo path`, seams acordadas, `TDD plan`, `Scope out`/o que não mexer e critério de aceite. Se faltar decisão ou a descoberta invalidar o plano, pare e devolva a pergunta ao Orquestrador.
2. **Escrever o teste vermelho na seam:** um teste que falha (`red`) na seam acordada, depois a implementação mínima para passar (`green`), e só então o próximo comportamento. Se a seam não estiver no handoff/spec, pergunte antes de testar.
3. **Testar comportamento observável:** asserte na seam pública. Mocks ficam nas fronteiras externas (API externa, relógio, aleatoriedade, rede); módulos próprios rodam reais. Valores esperados vêm de fonte independente (spec, literal, exemplo trabalhado), nunca recalculados como o código.
4. **Feedback loop:** rode typecheck/lint com frequência, arquivo de teste isolado durante o loop e a suíte completa uma vez ao final. Antes de reportar, rode o comando exato de aceite do handoff.
5. **Commit/branch:** o padrão é não commitar; commite apenas quando o handoff autorizar explicitamente, seguindo a branch/worktree indicada.
6. **Retornar curto:** status, arquivos alterados, resumo do diff, comandos de aceite e saída resumida. Achado que muda o plano volta como pergunta ao Orquestrador.
