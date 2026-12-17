# Padrão obrigatório de interface — SIAAG

Este documento é a referência para módulos existentes e novos. Nenhum módulo deve criar uma identidade visual própria.

## 1. Fonte única de estilos
- O layout principal carrega `app/static/css/action-system.css` depois dos CSS específicos dos módulos.
- Regras globais de cores, cabeçalhos e ações devem ser mantidas nesse arquivo.
- CSS de módulo pode organizar layout e componentes específicos, mas não redefinir a identidade visual global.
- Não duplicar estilos de botões com novas classes ou cores.

## 2. Paleta institucional
- Verde principal: `#176b3a`.
- Verde de hover: `#10552d`.
- Verde escuro de cabeçalhos: `#111816`, `#1b2920`, `#063e23`.
- Verde claro de apoio: `#eef5ef`.
- Texto principal: `#26352a`.
- Superfícies: branco e cinzas claros.
- Bordas: `#e0e8e1`.
- Eyebrow/destaque em cabeçalho escuro: `#a9d9b2`.
- Vermelho, amarelo e outras cores são reservados a estados semânticos (erro, alerta, perigo), nunca à identidade principal de um módulo.
- Gráficos podem usar diferenciação de séries quando necessária à leitura dos dados, sem mudar a cor institucional da interface.

## 3. Ações e botões
- Ação principal: classe já padronizada, por exemplo `.btn-primary` ou `.mod-btn mod-btn-primary`.
- Ação secundária/voltar/cancelar/limpar: classe secundária existente.
- Ação destrutiva: classe de perigo existente; exigir confirmação quando alterar ou excluir dados.
- Botões de ação devem ter rótulo claro, altura, espaçamento, raio e estados de foco/hover/disabled padronizados.
- Ação que envia formulário usa `<button type="submit">`.
- Ação que apenas executa comportamento na tela usa `<button type="button">`.
- Navegação para outra rota usa `<a href>` por semântica e acessibilidade, mas recebe a mesma aparência visual de botão. Não usar link sem estilo como ação principal.
- Em tabelas, ações usam a variante compacta do padrão global.

## 4. Cabeçalhos e conteúdo
- Todo módulo usa cabeçalho institucional escuro com borda verde clara, título branco e descrição clara.
- Eyebrow usa verde claro e caixa alta.
- Painéis e cartões usam fundo branco, borda neutra e sombra discreta.
- Títulos de painéis usam verde escuro.
- Espaçamentos, tipografia e hierarquia devem seguir os componentes compartilhados.

## 5. Regras para novos módulos
1. Estender `base.html`.
2. Reutilizar classes e componentes existentes.
3. Não criar novas cores, botões, cabeçalhos ou padrões de status sem aprovação.
4. Incluir CSS específico apenas para estrutura e necessidades exclusivas do módulo.
5. Confirmar responsividade, foco por teclado, contraste e comportamento dos botões.
6. Antes de concluir, comparar visualmente o módulo com Animais, Pesquisa e Patrimônio.
