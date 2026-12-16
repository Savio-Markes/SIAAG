/**
 * SIAAG — Inicialização dos ícones Lucide
 * Mantém os ícones vetoriais consistentes sem interferir nos eventos da aplicação.
 */
(() => {
    "use strict";

    function renderLucideIcons() {
        if (!window.lucide || typeof window.lucide.createIcons !== "function") {
            console.warn("Lucide não foi carregado; os ícones serão mantidos sem substituição.");
            return;
        }

        window.lucide.createIcons({
            attrs: {
                "stroke-width": 1.8,
                "stroke-linecap": "round",
                "stroke-linejoin": "round"
            }
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", renderLucideIcons, { once: true });
    } else {
        renderLucideIcons();
    }
})();
