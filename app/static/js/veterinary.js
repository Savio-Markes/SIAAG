
document.addEventListener("DOMContentLoaded", function () {
    const formulario = document.getElementById("atendimentoForm");

    if (!formulario) {
        return;
    }

    const botaoSalvar = formulario.querySelector(
        'button[type="submit"]'
    );

    const feedback = document.getElementById("atendimentoFeedback");

    formulario.addEventListener("submit", function (evento) {
        if (!formulario.checkValidity()) {
            return;
        }

        if (botaoSalvar) {
            botaoSalvar.disabled = true;
            botaoSalvar.textContent = "Salvando...";
            botaoSalvar.setAttribute("aria-busy", "true");
        }

        if (feedback) {
            feedback.hidden = false;
            feedback.textContent = "Enviando atendimento...";
            feedback.classList.remove("is-error");
            feedback.classList.add("is-success");
        }
    });
});

