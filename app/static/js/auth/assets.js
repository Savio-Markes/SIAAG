
document.addEventListener("DOMContentLoaded", function () {
    const campoBusca = document.getElementById("filtroPatrimonio");
    const filtroSituacao = document.getElementById("filtroSituacao");
    const listaPatrimonios = document.getElementById("listaPatrimonios");
    const feedback = document.getElementById("patrimonioFeedback");

    if (!campoBusca || !filtroSituacao || !listaPatrimonios) {
        return;
    }

    function filtrarPatrimonios() {
        const busca = campoBusca.value.trim().toLowerCase();
        const situacaoSelecionada = filtroSituacao.value.trim().toLowerCase();

        const linhas = listaPatrimonios.querySelectorAll("tr:not(#emptyPatrimonios)");
        let encontrados = 0;

        linhas.forEach(function (linha) {
            const colunas = linha.querySelectorAll("td");

            if (colunas.length < 6) {
                return;
            }

            const codigo = colunas[0].textContent.toLowerCase();
            const nome = colunas[1].textContent.toLowerCase();
            const situacao = colunas[5].textContent.trim().toLowerCase();

            const correspondeBusca =
                nome.includes(busca) || codigo.includes(busca);

            const correspondeSituacao =
                !situacaoSelecionada || situacao.includes(situacaoSelecionada);

            const mostrar = correspondeBusca && correspondeSituacao;

            linha.hidden = !mostrar;

            if (mostrar) {
                encontrados++;
            }
        });

        if (feedback) {
            if (linhas.length > 0 && encontrados === 0) {
                feedback.textContent = "Nenhum patrimônio corresponde aos filtros.";
            } else {
                feedback.textContent = "";
            }
        }
    }

    campoBusca.addEventListener("input", filtrarPatrimonios);
    filtroSituacao.addEventListener("change", filtrarPatrimonios);
});
