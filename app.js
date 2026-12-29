"use strict";
const $=s=>document.querySelector(s);
let projects=[];
function el(tag, text, cls){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;}
async function request(url, data){
  const res=await fetch(url,data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-Handover-Request":"1"},body:JSON.stringify(data)});
  if(!res.ok){let result;try{result=await res.json()}catch{}throw new Error(result?.error||"Request failed.");}return res.json();
}
function message(text){$("#message").textContent=text;}
async function refresh(){projects=await request("/api/projects");render();}
async function save(url, body, success){try{await request(url,body);await refresh();message(success||"Saved.");return true;}catch(e){message(e.message);return false;}}
function render(){
  const allDone=p=>p.tasks.every(x=>x.done);
  $("#open").textContent=projects.filter(p=>!allDone(p)).length;$("#complete").textContent=projects.filter(allDone).length;
  const query=$("#search").value.trim().toLowerCase(),root=$("#projects");root.replaceChildren();
  const filtered=projects.filter(p=>(p.name+" "+p.site).toLowerCase().includes(query));
  if(!filtered.length)root.append(el("div",projects.length?"No matching projects.":"No projects yet. Add your first website above.","empty"));
  for(const p of filtered){
    const card=el("article",undefined,"project"),header=el("div",undefined,"project-head"),title=el("div");title.append(el("h3",p.name));if(p.site)title.append(el("p",p.site,"site"));
    const del=el("button","Delete","small delete");del.type="button";del.onclick=()=>{if(confirm("Permanently delete this project and its tasks?"))save("/api/delete",{id:p.id},"Project deleted.");};header.append(title,del);card.append(header);
    const done=p.tasks.filter(x=>x.done).length,progress=el("div",undefined,"progress"),bar=el("progress");bar.max=p.tasks.length||1;bar.value=done;bar.setAttribute("aria-label","Checklist completion");progress.append(el("p",done+" of "+p.tasks.length+" complete"),bar);card.append(progress);
    const list=el("ul",undefined,"tasks");for(const task of p.tasks){const li=el("li"),label=el("label",undefined,task.done?"done":""),check=el("input");check.type="checkbox";check.checked=!!task.done;check.onchange=async()=>{check.disabled=true;if(!await save("/api/toggle",{id:task.id,done:check.checked})){check.checked=!check.checked;check.disabled=false;}};label.append(check,document.createTextNode(task.label));li.append(label);list.append(li);}card.append(list);
    const custom=el("form"),label=el("label","Custom checklist item"),input=el("input"),add=el("button","Add item","small");input.required=true;input.maxLength=120;input.placeholder="e.g. Send maintenance guide";label.append(input);custom.append(label,add);custom.onsubmit=async e=>{e.preventDefault();add.disabled=true;if(!await save("/api/task",{project:p.id,label:input.value},"Checklist item added."))add.disabled=false;};card.append(custom);root.append(card);
  }
}
$("#new").onsubmit=async e=>{e.preventDefault();const form=e.currentTarget,button=form.querySelector("button");button.disabled=true;const data=Object.fromEntries(new FormData(form));if(await save("/api/projects",data,"Project added."))form.reset();button.disabled=false;};
$("#search").addEventListener("input",render);
refresh().catch(e=>message(e.message));
