/* Filtros client-side para tabelas já renderizadas pelo Flask. */
document.addEventListener("DOMContentLoaded", () => {
  const normalize = value => String(value || "")
    .toLocaleLowerCase("pt-BR")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim();

  const controls = [...document.querySelectorAll("[data-filter-table]")];
  const tables = new Map();

  controls.forEach(control => {
    const tableId = control.dataset.filterTable;
    const table = document.getElementById(tableId);
    if (!table) return;
    if (!tables.has(tableId)) {
      const rows = [...table.querySelectorAll("tbody tr")].filter(row => !row.querySelector("td[colspan]"));
      const message = table.closest(".mod-panel")?.querySelector(".mod-no-results");
      tables.set(tableId, {table, rows, message});
    }
  });

  function apply(tableId) {
    const data = tables.get(tableId);
    if (!data) return;
    const related = controls.filter(control => control.dataset.filterTable === tableId);
    let visible = 0;

    data.rows.forEach(row => {
      const matches = related.every(control => {
        const columns = (control.dataset.filterColumn || "").split(",").map(Number);
        const value = normalize(control.value);
        if (!value) return true;
        const text = columns.map(index => row.cells[index]?.textContent || "").join(" ");
        return normalize(text).includes(value);
      });
      row.hidden = !matches;
      if (matches) visible++;
    });

    if (data.message) data.message.hidden = data.rows.length === 0 || visible > 0;
  }

  controls.forEach(control => {
    const eventName = control.tagName === "SELECT" ? "change" : "input";
    control.addEventListener(eventName, () => apply(control.dataset.filterTable));
  });
});
