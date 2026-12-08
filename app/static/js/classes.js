
document.addEventListener("DOMContentLoaded", () => {
    const campoAula = document.getElementById("filtroAula");
    const campoTurma = document.getElementById("filtroTurma");
    const listaAulas = document.getElementById("listaAulas");

    if (!listaAulas) return;

    const linhas = Array.from(listaAulas.querySelectorAll("tr"))
        .filter((linha) => !linha.querySelector("td[colspan]"));

    function normalizar(texto) {
        return texto
            .toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .trim();
    }

    function filtrarAulas() {
        const buscaAula = normalizar(campoAula?.value || "");
        const buscaTurma = normalizar(campoTurma?.value || "");

        let quantidadeVisivel = 0;

        linhas.forEach((linha) => {
            const titulo = normalizar(linha.cells[0]?.textContent || "");
            const turma = normalizar(linha.cells[2]?.textContent || "");

            const correspondeAula = titulo.includes(buscaAula);
            const correspondeTurma = turma.includes(buscaTurma);

            const mostrar = correspondeAula && correspondeTurma;

            linha.hidden = !mostrar;

            if (mostrar) {
                quantidadeVisivel++;
            }
        });

        let mensagem = document.getElementById("aulasSemResultados");

        if (linhas.length > 0 && quantidadeVisivel === 0) {
            if (!mensagem) {
                mensagem = document.createElement("tr");
                mensagem.id = "aulasSemResultados";

                const coluna = document.createElement("td");
                coluna.colSpan = 6;
                coluna.className = "empty-state";
                coluna.textContent =
                    "Nenhuma aula encontrada com esses filtros.";

                mensagem.appendChild(coluna);
                listaAulas.appendChild(mensagem);
            }

            mensagem.hidden = false;
        } else if (mensagem) {
            mensagem.hidden = true;
        }
    }

    campoAula?.addEventListener("input", filtrarAulas);
    campoTurma?.addEventListener("input", filtrarAulas);
});
