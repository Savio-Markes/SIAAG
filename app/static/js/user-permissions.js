document.addEventListener("DOMContentLoaded", async () => {
  const cfg=window.SIAAG_PERMISSIONS_CONFIG||{};
  const loading=document.getElementById("permissionsLoading");
  const list=document.getElementById("permissionsList");
  const feedback=document.getElementById("permissionsFeedback");
  const labels={
    "dashboard":"Painel","usuarios":"Usuários","animais":"Animais","veterinaria":"Saúde animal",
    "estoque":"Estoque","atividades":"Atividades","aulas":"Aulas práticas","pesquisa":"Pesquisa",
    "patrimonio":"Patrimônio","relatorios":"Relatórios","auditoria":"Auditoria"
  };
  const actionLabels={visualizar:"Visualizar",administrar:"Administrar",criar:"Cadastrar",editar:"Editar",registrar:"Registrar",consultar_historico:"Consultar histórico",criar_produto:"Cadastrar produto",movimentar:"Movimentar",excluir:"Excluir",registrar_manutencao:"Registrar manutenção"};
  function showMessage(msg,error=false){feedback.textContent=msg;feedback.classList.toggle("users-feedback--error",error);}
  async function request(url,method,body){
    const r=await fetch(url,{method,headers:{"Accept":"application/json","Content-Type":"application/json"},credentials:"same-origin",...(body?{body:JSON.stringify(body)}:{})});
    const data=await r.json();if(!r.ok)throw new Error(data.erro||"Falha ao atualizar permissão.");return data;
  }
  async function load(){
    try{
      const data=await request("/usuarios/"+cfg.userId+"/permissoes","GET");
      const current=new Set(data.permissoes||[]);
      list.replaceChildren();
      const groups=new Map();
      cfg.available.forEach(code=>{const [module,...action]=code.split(".");if(!groups.has(module))groups.set(module,[]);groups.get(module).push({code,action:action.join(".")});});
      groups.forEach((items,module)=>{
        const section=document.createElement("section");section.className="users-permission-group";
        const h=document.createElement("h3");h.textContent=labels[module]||module;section.appendChild(h);
        items.forEach(item=>{
          const label=document.createElement("label");label.className="users-permission-item";
          const input=document.createElement("input");input.type="checkbox";input.checked=current.has(item.code);input.disabled=!cfg.canEdit;
          const span=document.createElement("span");span.textContent=actionLabels[item.action]||item.action.replaceAll("_"," ");
          const code=document.createElement("small");code.textContent=item.code;
          label.append(input,span,code);input.addEventListener("change",async()=>{
            input.disabled=true;
            try{
              if(input.checked){await request("/usuarios/"+cfg.userId+"/permissoes","POST",{codigo:item.code});current.add(item.code);showMessage("Permissão concedida.");}
              else{await request("/usuarios/"+cfg.userId+"/permissoes/"+encodeURIComponent(item.code),"DELETE");current.delete(item.code);showMessage("Permissão revogada.");}
            }catch(e){input.checked=!input.checked;showMessage(e.message,true);}
            finally{input.disabled=!cfg.canEdit;}
          });
          section.appendChild(label);
        });
        list.appendChild(section);
      });
      loading.hidden=true;list.hidden=false;
    }catch(e){loading.textContent=e.message;loading.classList.add("users-state--error");}
  }
  load();
});