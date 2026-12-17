document.addEventListener("DOMContentLoaded", () => {
  const body = document.getElementById("usersTableBody");
  const feedback = document.getElementById("usersFeedback");
  const search = document.getElementById("usersSearch");
  const count = document.getElementById("usersCount");
  const config = window.SIAAG_USERS_CONFIG || {canAdmin:false};
  let users = [];
  const norm = value => String(value ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("pt-BR");
  const active = value => value === true || value === 1 || value === "1";

  function cell(value, cls="") {
    const td=document.createElement("td"); td.textContent=value ?? "—"; if(cls) td.className=cls; return td;
  }
  function action(label, cls, handler) {
    const btn=document.createElement("button"); btn.type="button"; btn.className=cls; btn.textContent=label; btn.addEventListener("click",handler); return btn;
  }
  function render() {
    const term=norm(search.value);
    const filtered=users.filter(u=>norm([u.nome,u.login,u.funcao_referencia].join(" ")).includes(term));
    body.replaceChildren();
    count.textContent=String(filtered.length)+" usuário(s)";
    if(!filtered.length){
      const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=config.canAdmin?5:4; td.className="users-empty-cell";
      td.textContent=users.length?"Nenhum usuário encontrado.":"Nenhum usuário cadastrado.";
      tr.appendChild(td);body.appendChild(tr);return;
    }
    filtered.forEach(u=>{
      const tr=document.createElement("tr");
      tr.append(cell(u.nome,"users-primary-cell"),cell(u.login),cell(u.funcao_referencia));
      const status=cell(""); const badge=document.createElement("span");
      badge.className=active(u.ativo)?"users-status users-status--active":"users-status users-status--inactive";
      badge.textContent=active(u.ativo)?"Ativo":"Inativo";status.appendChild(badge);tr.appendChild(status);
      if(config.canAdmin){
        const td=cell(""); const group=document.createElement("div");group.className="users-actions";
        group.appendChild(action("Editar","users-action",()=>location.href="/usuarios/"+u.id+"/editar"));
        group.appendChild(action("Permissões","users-action",()=>location.href="/usuarios/"+u.id+"/permissoes/gerenciar"));
        if(String(u.id)!==String(config.currentUserId)){
          group.appendChild(action(active(u.ativo)?"Bloquear":"Ativar","users-action users-action--muted",()=>toggleStatus(u)));
        }
        td.appendChild(group);tr.appendChild(td);
      }
      body.appendChild(tr);
    });
  }
  async function toggleStatus(u) {
    const next=!active(u.ativo);
    if(!confirm((next?"Ativar":"Bloquear")+" a conta de "+u.nome+"?")) return;
    try{
      const r=await fetch("/usuarios/"+u.id+"/status",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},credentials:"same-origin",body:JSON.stringify({ativo:next})});
      const data=await r.json();if(!r.ok)throw new Error(data.erro||"Não foi possível alterar a situação.");
      u.ativo=next;feedback.textContent=data.mensagem;render();
    }catch(e){feedback.textContent=e.message;feedback.classList.add("users-feedback--error");}
  }
  async function load(){
    feedback.textContent="";body.innerHTML='<tr><td colspan="'+(config.canAdmin?5:4)+'" class="users-empty-cell">Carregando usuários…</td></tr>';
    try{
      const r=await fetch("/usuarios/",{headers:{"Accept":"application/json"},credentials:"same-origin"});
      const data=await r.json();if(!r.ok)throw new Error(data.erro||"Falha ao consultar usuários (HTTP "+r.status+").");
      users=Array.isArray(data.usuarios)?data.usuarios:[];render();
    }catch(e){body.innerHTML='<tr><td colspan="'+(config.canAdmin?5:4)+'" class="users-empty-cell"></td></tr>';body.querySelector("td").textContent=e.message;feedback.textContent="Verifique sua sessão e as permissões usuarios.visualizar.";feedback.classList.add("users-feedback--error");}
  }
  search.addEventListener("input",render);load();
});