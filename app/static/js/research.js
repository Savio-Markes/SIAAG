
document.addEventListener("DOMContentLoaded", () => {
    const campoBusca = document.getElementById("pesquisaBusca");
    const filtroSituacao = document.getElementById("pesquisaSituacao");
    const tabela = document.getElementById("researchTableBody");
    const mensagemSemResultados = document.getElementById("researchNoResults");

    if (!tabela) return;

    const linhas = Array.from(tabela.querySelectorAll("tr")).filter((linha) => {
        return !linha.classList.contains("research-empty") &&
               !linha.querySelector("td[colspan]");
    });

    function normalizar(texto) {
        return texto
            .toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .trim();
    }

    function filtrarPesquisas() {
        const busca = normalizar(campoBusca?.value || "");
        const situacaoSelecionada = normalizar(filtroSituacao?.value || "");

        let quantidadeVisivel = 0;

        linhas.forEach((linha) => {
            const titulo = normalizar(linha.cells[0]?.textContent || "");
            const area = normalizar(linha.cells[1]?.textContent || "");
            const situacao = normalizar(linha.cells[5]?.textContent || "");

            const correspondeBusca =
                titulo.includes(busca) || area.includes(busca);

            const correspondeSituacao =
                !situacaoSelecionada ||
                situacao.includes(situacaoSelecionada);

            const mostrar = correspondeBusca && correspondeSituacao;

            linha.hidden = !mostrar;

            if (mostrar) {
                quantidadeVisivel++;
            }
        });

        if (mensagemSemResultados) {
            mensagemSemResultados.hidden =
                linhas.length === 0 || quantidadeVisivel > 0;
        }
    }

    campoBusca?.addEventListener("input", filtrarPesquisas);
    filtroSituacao?.addEventListener("change", filtrarPesquisas);

    filtrarPesquisas();
});
