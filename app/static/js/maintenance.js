
document.addEventListener("DOMContentLoaded", () => {
    const tabela = document.querySelector(".data-table");

    if (!tabela) return;

    const corpoTabela = tabela.querySelector("tbody");

    if (!corpoTabela) return;

    const linhas = Array.from(corpoTabela.querySelectorAll("tr"))
        .filter((linha) => !linha.querySelector("td[colspan]"));

    // Cria o campo de pesquisa
    const campoPesquisa = document.createElement("input");

    campoPesquisa.type = "search";
    campoPesquisa.id = "pesquisaManutencao";
    campoPesquisa.placeholder = "Pesquisar manutenção...";
    campoPesquisa.setAttribute("aria-label", "Pesquisar manutenção");

    campoPesquisa.style.width = "100%";
    campoPesquisa.style.maxWidth = "400px";
    campoPesquisa.style.padding = "11px 13px";
    campoPesquisa.style.marginBottom = "20px";
    campoPesquisa.style.border = "1px solid #dce5df";
    campoPesquisa.style.borderRadius = "7px";
    campoPesquisa.style.fontSize = "14px";

    const areaTabela = tabela.closest(".table-responsive") || tabela;

    areaTabela.parentNode.insertBefore(campoPesquisa, areaTabela);

    // Cria mensagem para pesquisas sem resultados
    const mensagem = document.createElement("p");

    mensagem.textContent = "Nenhuma manutenção encontrada.";
    mensagem.hidden = true;
    mensagem.style.padding = "20px";
    mensagem.style.textAlign = "center";
    mensagem.style.color = "#829087";

    areaTabela.parentNode.insertBefore(mensagem, areaTabela.nextSibling);

    function normalizar(texto) {
        return texto
            .toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .trim();
    }

    function pesquisar() {
        const termo = normalizar(campoPesquisa.value);
        let resultados = 0;

        linhas.forEach((linha) => {
            const conteudo = normalizar(linha.textContent);
            const encontrou = conteudo.includes(termo);

            linha.hidden = !encontrou;

            if (encontrou) {
                resultados++;
            }
        });

        mensagem.hidden = linhas.length === 0 || resultados > 0;
    }

    campoPesquisa.addEventListener("input", pesquisar);
});
