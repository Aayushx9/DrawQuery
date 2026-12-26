const $=id=>document.getElementById(id);let ex=R.examples[0],read=false;
function show(){$("img").src=`assets/${ex.key}${read?"-read":""}.png`;$("sql").textContent=ex.sql;$("warn").textContent=ex.warnings.length?"Flagged for review: "+ex.warnings.join(" "):"No ambiguities flagged for this diagram."}
function seg(id,items,pick){items.forEach((label,i)=>{const b=document.createElement("button");b.type="button";b.textContent=label;b.setAttribute("aria-pressed",i===0);b.onclick=()=>{[...$(id).children].forEach(c=>c.setAttribute("aria-pressed",c===b));pick(i);show()};$(id).append(b)})}
seg("examples",R.examples.map(e=>e.label),i=>ex=R.examples[i]);seg("views",["Drawing","What was detected"],i=>read=i===1);
for(const [name,v] of Object.entries(R.eval)){const share=v.exact_diagrams/v.diagrams,row=document.createElement("div");row.className="row";const b=document.createElement("b"),s=document.createElement("span"),t=document.createElement("i");
b.textContent=name;s.style.width=share*100+"%";t.textContent=`${v.exact_diagrams}/${v.diagrams}`;const w=document.createElement("div");w.append(s);s.style.display="block";row.append(b,w,t);$("bars").append(row)}
show();
